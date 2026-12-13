"""Modelos SQLAlchemy persistentes para registo de recetores e histórico de eventos."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    JSON,
    LargeBinary,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database import Base

# Um sinal de vida por minuto: a app mostra dados com no máximo 1 min e um recetor é dado como
# desligado ao fim de 3 min (3 sinais em falta). Era 300 s até 2026-12-05.
DEFAULT_HEARTBEAT_INTERVAL_S = 60


class Device(Base):
    """Hash do token do recetor, divisão atribuída e sinal de vida mais recente."""

    __tablename__ = "devices"

    device_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    # Guarda apenas o hash SHA-256 para não expor as credenciais numa leitura da base de dados.
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    room_id: Mapped[str] = mapped_column(String(128), nullable=False)
    room_name: Mapped[str] = mapped_column(String(128), nullable=False)
    heartbeat_interval_s: Mapped[int] = mapped_column(
        Integer, nullable=False, default=DEFAULT_HEARTBEAT_INTERVAL_S
    )
    last_seen: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Guarda o último estado em JSON para preservar o sinal de vida completo.
    last_heartbeat: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Será usado pelo processo de notificações para evitar alertas offline repetidos.
    offline_notified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )


class DeviceEvent(Base):
    """Payload imutável de cada etapa, incluindo os campos originais enviados pelo recetor."""

    __tablename__ = "device_events"

    # A chave primária composta garante idempotência independente para cada etapa.
    event_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    stage: Mapped[str] = mapped_column(String(16), primary_key=True)
    device_id: Mapped[str] = mapped_column(
        ForeignKey("devices.device_id"), nullable=False, index=True
    )
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # Preserva o payload para investigação e eventual processamento de notificações.
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)


class Caregiver(Base):
    """Identidade Firebase persistida para associar cuidadores a dispositivos."""

    __tablename__ = "caregivers"

    uid: Mapped[str] = mapped_column(String(128), primary_key=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    # Nome do perfil Firebase; fica vazio nas contas criadas sem nome.
    name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # Escrito pelo próprio na app. Só o veem os cuidadores dos mesmos recetores.
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)


class CaregiverDevice(Base):
    """Associação muitos-para-muitos entre cuidadores e recetores."""

    __tablename__ = "caregiver_devices"

    caregiver_uid: Mapped[str] = mapped_column(
        ForeignKey("caregivers.uid", ondelete="CASCADE"), primary_key=True
    )
    device_id: Mapped[str] = mapped_column(
        ForeignKey("devices.device_id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class CaregiverFcmToken(Base):
    """Token FCM de uma instalação da app, associado a um cuidador."""

    __tablename__ = "caregiver_fcm_tokens"
    __table_args__ = (UniqueConstraint("token", name="uq_caregiver_fcm_tokens_token"),)

    token_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    caregiver_uid: Mapped[str] = mapped_column(
        ForeignKey("caregivers.uid", ondelete="CASCADE"), nullable=False, index=True
    )
    # O token tem de ser recuperável para enviar notificações; nunca o registar em logs.
    token: Mapped[str] = mapped_column(String(4096), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class NotificationOutbox(Base):
    """Notificação pronta a enviar, persistida para sobreviver a falhas do processo."""

    __tablename__ = "notification_outbox"

    notification_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    notification_key: Mapped[str] = mapped_column(
        String(256), nullable=False, unique=True
    )
    device_id: Mapped[str] = mapped_column(
        ForeignKey("devices.device_id", ondelete="CASCADE"), nullable=False, index=True
    )
    message_type: Mapped[str] = mapped_column(String(32), nullable=False)
    data: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class NotificationDelivery(Base):
    """Estado de envio de uma notificação para um token FCM específico."""

    __tablename__ = "notification_deliveries"

    notification_id: Mapped[str] = mapped_column(
        ForeignKey("notification_outbox.notification_id", ondelete="CASCADE"),
        primary_key=True,
    )
    token_id: Mapped[str] = mapped_column(
        ForeignKey("caregiver_fcm_tokens.token_id", ondelete="CASCADE"),
        primary_key=True,
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    claimed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_error: Mapped[str | None] = mapped_column(String(64), nullable=True)


class DeviceLabel(Base):
    """Prova do código da etiqueta de um recetor, exigida para o registar de novo."""

    __tablename__ = "device_labels"

    device_id: Mapped[str] = mapped_column(
        ForeignKey("devices.device_id", ondelete="CASCADE"), primary_key=True
    )
    # SHA-256 da prova enviada pela app. Nulo: um administrador libertou o recetor e o
    # próximo registo define a prova.
    proof_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class DeviceRoom(Base):
    """Descrição da sala onde está um recetor, feita na app (docs/rooms.md)."""

    __tablename__ = "device_rooms"

    device_id: Mapped[str] = mapped_column(
        ForeignKey("devices.device_id", ondelete="CASCADE"), primary_key=True
    )
    description: Mapped[dict] = mapped_column(JSON, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class DeviceClaim(Base):
    """Registo pendente de um recetor, até este usar o token que lhe foi escrito."""

    __tablename__ = "device_claims"
    __table_args__ = (
        UniqueConstraint(
            "device_id", "caregiver_uid", name="uq_device_claims_device_caregiver"
        ),
    )

    claim_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    # Não é uma chave estrangeira: o recetor pode ainda não existir.
    device_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    caregiver_uid: Mapped[str] = mapped_column(
        ForeignKey("caregivers.uid", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    proof_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    room_id: Mapped[str] = mapped_column(String(128), nullable=False)
    room_name: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )


class DeviceClaimAttempt(Base):
    """Pedido de registo, aceite ou não, para limitar quantos cada cuidador faz por hora."""

    __tablename__ = "device_claim_attempts"

    attempt_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    caregiver_uid: Mapped[str] = mapped_column(
        ForeignKey("caregivers.uid", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )


class Artifact(Base):
    """Modelo ou firmware publicado por um administrador."""

    __tablename__ = "artifacts"

    kind: Mapped[str] = mapped_column(String(16), primary_key=True)
    # ID do modelo ou versão do firmware.
    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    size: Mapped[int] = mapped_column(Integer, nullable=False)
    rooms: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    notes: Mapped[str] = mapped_column(String(512), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class ArtifactContent(Base):
    """Ficheiro de um artefacto. Fica à parte para as listas não carregarem os ficheiros."""

    __tablename__ = "artifact_contents"
    __table_args__ = (
        ForeignKeyConstraint(
            ["kind", "name"], ["artifacts.kind", "artifacts.name"], ondelete="CASCADE"
        ),
    )

    kind: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    content: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)


class TrainingRoom(Base):
    """Sala onde se gravaram dados de treino, com as medidas de dataset/rooms.json."""

    __tablename__ = "training_rooms"

    room: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # Ao longo da parede da porta, e daí para dentro da sala (docs/rooms.md).
    width_m: Mapped[float] = mapped_column(Float, nullable=False)
    depth_m: Mapped[float] = mapped_column(Float, nullable=False)
    area_m2: Mapped[float] = mapped_column(Float, nullable=False)
    ceiling_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    # A descrição completa, com a posição das placas em cada setup.
    description: Mapped[dict] = mapped_column(JSON, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class ModelDetails(Base):
    """Como foi treinado um modelo publicado e como se portou na validação cruzada."""

    __tablename__ = "model_details"
    __table_args__ = (
        ForeignKeyConstraint(
            ["kind", "name"], ["artifacts.kind", "artifacts.name"], ondelete="CASCADE"
        ),
    )

    kind: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    arch: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # capture: testado em capturas que não viu; room: em salas que não viu.
    split: Mapped[str | None] = mapped_column(String(16), nullable=True)
    trained_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Commit git do código de treino: os modelos de uma ronda de treino partilham-no.
    code_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    # Limiar de p(queda) do pacote.
    threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    distilled: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    seeds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    captures: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fall_captures: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Validação cruzada em todas as salas de treino, com o limiar do pacote.
    cv_fall_recall: Mapped[float | None] = mapped_column(Float, nullable=True)
    cv_false_alarms_per_hour: Mapped[float | None] = mapped_column(Float, nullable=True)
    # O bloco "catalog" dos metadados do pacote, tal como foi publicado.
    details: Mapped[dict] = mapped_column(JSON, nullable=False)


class ModelRoom(Base):
    """Sala de treino de um modelo: o que lá viu e como se portou nas capturas dessa sala."""

    __tablename__ = "model_rooms"
    __table_args__ = (
        ForeignKeyConstraint(
            ["kind", "name"],
            ["model_details.kind", "model_details.name"],
            ondelete="CASCADE",
        ),
    )

    kind: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    room: Mapped[str] = mapped_column(
        ForeignKey("training_rooms.room"), primary_key=True, index=True
    )
    captures: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fall_captures: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Capturas por setup, isto é, por posição das placas.
    setups: Mapped[dict[str, int]] = mapped_column(JSON, nullable=False)
    # SHA-256 da lista de capturas desta sala: igual em dois modelos, foram testados nas mesmas.
    data_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Validação cruzada nas capturas desta sala, com o limiar do pacote.
    cv_fall_events: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cv_fall_recall: Mapped[float | None] = mapped_column(Float, nullable=True)
    cv_state_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    cv_false_alarms_per_hour: Mapped[float | None] = mapped_column(Float, nullable=True)
