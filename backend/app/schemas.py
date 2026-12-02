"""Modelos Pydantic dos pedidos e respostas do contrato de dispositivos versão 1."""

import json
import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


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
