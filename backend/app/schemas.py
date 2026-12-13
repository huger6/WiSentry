"""Modelos Pydantic dos pedidos e respostas do contrato de dispositivos versão 1."""

import json
import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class DevicePayload(BaseModel):
    # Aceita campos futuros sem os interpretar e guarda-os no payload para investigação.
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    # Usa um alias porque "schema" também é um atributo da classe BaseModel do Pydantic.
    schema_version: Literal[1] = Field(alias="schema")
    device_id: str = Field(pattern=r"^wisentry-[0-9a-f]{12}$")

    def to_storage(self) -> dict:
        """Devolve todos os campos recebidos num formato que o PostgreSQL aceita."""
        # Passar por JSON troca NaN e infinito por null; o PostgreSQL recusa esses valores.
        return json.loads(self.model_dump_json(by_alias=True))


class EventPayload(DevicePayload):
    event_id: str
    stage: Literal["detected", "assessed"]
    type: Literal["possible_fall"]
    severity: Literal["pending", "no_recovery", "recovered", "unknown"]
    age_ms: int = Field(ge=0)
    room_id: str
    room_name: str
    probability: float = Field(ge=0, le=1, allow_inf_nan=False)
    model_id: str
    model_hash: str
    firmware: str

    @model_validator(mode="after")
    def validate_stage_severity(self) -> "EventPayload":
        """Associa o identificador ao dispositivo e valida a gravidade da etapa."""
        if not re.fullmatch(
            rf"{re.escape(self.device_id)}-[0-9]+-[0-9]+", self.event_id
        ):
            raise ValueError("event_id must match the device, boot count and sequence")
        if self.stage == "detected" and self.severity != "pending":
            raise ValueError("detected events must have pending severity")
        if self.stage == "assessed" and self.severity == "pending":
            raise ValueError("assessed events must have an assessed severity")
        return self


class HeartbeatPayload(DevicePayload):
    """Estado validado do recetor, com valores por omissão compatíveis com o protocolo."""

    firmware: str
    boot_count: int = Field(ge=0)
    uptime_s: int = Field(ge=0)
    reset_reason: Literal[
        "power_on", "software", "panic", "watchdog", "brownout", "other"
    ]
    state: Literal[
        "provisioning", "warming_up", "detecting", "no_model", "model_incompatible"
    ]
    room_id: str
    rssi: int
    wifi_channel: int = Field(ge=1, le=196)
    csi_rate_hz: float = Field(ge=0, allow_inf_nan=False)
    model_id: str
    model_hash: str
    model_source: Literal["default", "uploaded", "none"]
    model_status: Literal["ok", "incompatible", "none"]
    warnings: list[
        Literal["channel_mismatch", "bandwidth_mismatch", "low_csi_rate", "queue_full"]
    ] = Field(default_factory=list)
    pending_events: int = Field(default=0, ge=0)
    last_error: str = ""
    free_heap: int = Field(default=0, ge=0)


class EventReceipt(BaseModel):
    """Indica ao recetor se a etapa do evento foi guardada agora ou já existia."""

    accepted: bool = True
    duplicate: bool


class CaregiverIdentity(BaseModel):
    """Identidade verificada do cuidador autenticado pelo Firebase."""

    uid: str
    email: str | None = None
    name: str | None = None
    phone: str | None = None


PHONE_PATTERN = re.compile(r"\+?[0-9 ()-]{6,24}")


class CaregiverUpdate(BaseModel):
    """O que o cuidador muda no seu perfil. Um número vazio ou nulo apaga-o."""

    phone: str | None

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str | None) -> str | None:
        value = (value or "").strip()
        if not value:
            return None
        if not PHONE_PATTERN.fullmatch(value) or sum(c.isdigit() for c in value) < 6:
            raise ValueError("phone must be a phone number")
        return value


class OtherCaregiver(BaseModel):
    """Outro cuidador do mesmo recetor: avisado dos mesmos alertas."""

    name: str | None
    phone: str | None


class FcmTokenRegistration(BaseModel):
    """Token de uma instalação da app a registar para notificações."""

    token: str = Field(min_length=20, max_length=4096, pattern=r"^\S+$")


class FcmTokenReceipt(BaseModel):
    """Identificador opaco do token FCM que pode ser removido pelo cuidador."""

    token_id: str


class CaregiverDeviceSummary(BaseModel):
    """Resumo de um dispositivo já associado ao cuidador autenticado."""

    device_id: str
    room_id: str
    room_name: str
    last_seen: datetime | None
    last_heartbeat: dict | None
    # Os outros cuidadores deste recetor, sem o email de cada um.
    other_caregivers: list[OtherCaregiver] = Field(default_factory=list)


class AlertSummary(BaseModel):
    """Uma possível queda, com a avaliação mais recente."""

    event_id: str
    device_id: str
    room_id: str
    room_name: str
    occurred_at: datetime
    severity: Literal["pending", "no_recovery", "recovered", "unknown"]


ROOM_NAME_MAX_BYTES = 48


def check_room_name(value: str) -> str:
    """Aplica as regras do recetor (config_rules.c), para ele não recusar o nome depois."""
    if not 1 <= len(value.encode("utf-8")) <= ROOM_NAME_MAX_BYTES:
        raise ValueError(f"room_name must have 1 to {ROOM_NAME_MAX_BYTES} bytes")
    if any(ord(character) < 0x20 or ord(character) == 0x7F for character in value):
        raise ValueError("room_name must not have control characters")
    return value


class DeviceClaimRequest(BaseModel):
    """Pedido da app para registar o recetor que o utilizador está a configurar."""

    device_id: str = Field(pattern=r"^wisentry-[0-9a-f]{12}$")
    room_id: str = Field(pattern=r"^[A-Za-z0-9._-]{1,36}$")
    room_name: str
    # SHA-256 que só se calcula com o código da etiqueta (docs/backend_api.md).
    label_proof: str = Field(pattern=r"^[0-9a-f]{64}$")

    _room_name = field_validator("room_name")(check_room_name)


class DeviceClaimReceipt(BaseModel):
    """Token a escrever no recetor. Só é devolvido uma vez."""

    device_id: str
    device_token: str
    expires_at: datetime


class DeviceUpdate(BaseModel):
    """Campos de um recetor que o cuidador pode alterar."""

    room_name: str

    _room_name = field_validator("room_name")(check_room_name)


class RoomDescription(BaseModel):
    """Sala descrita na app; description é nulo enquanto ninguém a descreveu."""

    description: dict | None
    updated_at: datetime | None


class ModelTrainingRoom(BaseModel):
    """Sala onde um modelo foi treinado, e como se portou nas capturas dela."""

    room: str
    captures: int | None
    fall_captures: int | None
    # Capturas por setup (posição das placas, dataset/rooms.json).
    setups: dict[str, int]
    # Validação cruzada nesta sala, com o limiar do pacote.
    fall_recall: float | None
    false_alarms_per_hour: float | None


class ModelSummary(BaseModel):
    """Modelo que o cuidador pode instalar."""

    model_id: str
    sha256: str
    size: int
    rooms: list[str]
    notes: str
    created_at: datetime
    # Desde o script 009. Nulos num modelo publicado sem detalhes.
    run_id: str | None = None
    trained_at: datetime | None = None
    # Commit do código de treino: o mesmo em todos os modelos de uma ronda de treino.
    code_version: str | None = None
    threshold: float | None = None
    # capture: testado em capturas que não viu; room: em salas que não viu.
    split: str | None = None
    distilled: bool | None = None
    captures: int | None = None
    # Validação cruzada em todas as salas de treino, com o limiar do pacote.
    fall_recall: float | None = None
    false_alarms_per_hour: float | None = None
    # Treinado com as capturas mais recentes de cada uma das suas salas: entra nas recomendações.
    current: bool = False
    training_rooms: list[ModelTrainingRoom] = Field(default_factory=list)


class ModelResult(BaseModel):
    """O que decidiu a escolha: a validação cruzada numa sala, ou em todas (room nulo)."""

    room: str | None
    fall_recall: float | None
    false_alarms_per_hour: float | None


class ModelCandidate(ModelSummary):
    """Modelo proposto para uma sala."""

    result: ModelResult


class TrainingRoomMatch(BaseModel):
    """Sala de treino, comparada com a sala descrita."""

    room: str
    kind: str | None
    width_m: float
    depth_m: float
    area_m2: float
    # 0 quando os lados são iguais; até max_size_difference conta como parecida.
    size_difference: float
    similar: bool


class ModelRecommendation(BaseModel):
    """O modelo para uma sala, escolhido pelo tamanho dela (docs/rooms.md)."""

    width_m: float
    depth_m: float
    area_m2: float
    # similar_room: pela sala de treino mais parecida; general: nenhuma é parecida, vai o modelo
    # treinado em mais salas; none: não há modelos com detalhes.
    basis: Literal["similar_room", "general", "none"]
    # A sala de treino cujos resultados decidiram. Nula em general e none.
    room: str | None
    max_size_difference: float
    max_false_alarms_per_hour: float
    # Da mais parecida para a menos.
    training_rooms: list[TrainingRoomMatch]
    model: ModelCandidate | None
    alternatives: list[ModelCandidate]


class FirmwareSummary(BaseModel):
    """Versão de firmware que o cuidador pode instalar."""

    version: str
    sha256: str
    size: int
    notes: str
    created_at: datetime
