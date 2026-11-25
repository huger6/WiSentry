"""Modelos SQLAlchemy persistentes para registo de recetores e histórico de eventos."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database import Base


class Device(Base):
    """Hash do token do recetor, divisão atribuída e sinal de vida mais recente."""

    __tablename__ = "devices"

    device_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    # Guarda apenas o hash SHA-256 para não expor as credenciais numa leitura da base de dados.
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    room_id: Mapped[str] = mapped_column(String(128), nullable=False)
    room_name: Mapped[str] = mapped_column(String(128), nullable=False)
    heartbeat_interval_s: Mapped[int] = mapped_column(
        Integer, nullable=False, default=300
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
