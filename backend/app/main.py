"""API HTTP do WiSentry que recebe eventos e sinais de vida dos recetores."""

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
from typing import Iterator

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from starlette.middleware import Middleware
from starlette.responses import JSONResponse

from backend.app.database import Base, create_database_engine
from backend.app.models import Device, DeviceEvent
from backend.app.schemas import EventPayload, EventReceipt, HeartbeatPayload


# Encaminha credenciais em falta ou malformadas para authenticate_device devolver 401.
bearer_scheme = HTTPBearer(auto_error=False)


class DevicePayloadSizeLimit:
    """Rejeita pedidos demasiado grandes antes de o FastAPI analisar o respetivo JSON."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        limited_paths = {"/v1/events", "/v1/heartbeat"}
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"] not in limited_paths
        ):
            await self.app(scope, receive, send)
            return

        chunks = []
        size = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size > 1024:
                response = JSONResponse(
                    status_code=413, content={"detail": "Request body exceeds 1 KB."}
                )
                await response(scope, receive, send)
                return
            chunks.append(chunk)
            if not message.get("more_body", False):
                break

        body = b"".join(chunks)
        body_sent = False

        async def receive_body():
            nonlocal body_sent
            if body_sent:
                return await receive()
            # O middleware já consumiu os fragmentos; volta a disponibilizar o corpo à aplicação.
            body_sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        await self.app(scope, receive_body, send)


def get_session(request: Request) -> Iterator[Session]:
    """Fornece uma sessão SQLAlchemy a cada pedido e fecha-a no final."""
    session_factory: sessionmaker[Session] = request.app.state.session_factory
    with session_factory() as session:
        yield session


def authenticate_device(
    payload_device_id: str,
    credentials: HTTPAuthorizationCredentials | None,
    session: Session,
) -> Device:
    """Autentica o dispositivo sem guardar nem comparar os tokens em bruto."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="A device bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    device = session.get(Device, payload_device_id)
    if device is None:
        raise HTTPException(status_code=401, detail="Invalid device credentials.")

    presented_hash = hashlib.sha256(credentials.credentials.encode("utf-8")).hexdigest()
    # A comparação em tempo constante evita revelar quantos caracteres do hash coincidem.
    if not hmac.compare_digest(device.token_hash, presented_hash):
        raise HTTPException(status_code=401, detail="Invalid device credentials.")
    return device


def check_content_encoding(request: Request) -> None:
    """Impõe o requisito do contrato de que o corpo JSON não seja comprimido."""
    if request.headers.get("content-encoding", "identity").lower() != "identity":
        raise HTTPException(
            status_code=415, detail="Compressed request bodies are not supported."
        )


def create_app(engine: Engine | None = None) -> FastAPI:
    """Cria a API; um engine injetado permite testar sem depender do PostgreSQL."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app_engine = engine or create_database_engine()
        # Cria o esquema inicial e falha no arranque se a base de dados estiver indisponível.
        Base.metadata.create_all(app_engine)
        with app_engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        app.state.engine = app_engine
        app.state.session_factory = sessionmaker(
            bind=app_engine, expire_on_commit=False
        )
        try:
            yield
        finally:
            # O engine de teste pertence à fixture, não à aplicação.
            if engine is None:
                app_engine.dispose()

    app = FastAPI(
        title="WiSentry Backend API",
        version="1.0.0",
        lifespan=lifespan,
        middleware=[Middleware(DevicePayloadSizeLimit)],
    )

    @app.get("/health")
    def health(session: Session = Depends(get_session)) -> dict[str, str]:
        """Indica que a API está saudável apenas se a consulta à base de dados tiver sucesso."""
        session.execute(select(1))
        return {"status": "ok", "database": "ok"}

    @app.post("/v1/events", response_model=EventReceipt)
    def receive_event(
        payload: EventPayload,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> EventReceipt:
        """Guarda uma etapa da queda uma única vez e confirma as tentativas repetidas do firmware."""
        check_content_encoding(request)
        device = authenticate_device(payload.device_id, credentials, session)
        existing = session.get(DeviceEvent, (payload.event_id, payload.stage))
        if existing is not None:
            # Impede que outro dispositivo reclame um evento com o mesmo identificador.
            if existing.device_id != device.device_id:
                raise HTTPException(
                    status_code=409,
                    detail="event_id already belongs to another device.",
                )
            return EventReceipt(duplicate=True)

        received_at = datetime.now(timezone.utc)
        event = DeviceEvent(
            event_id=payload.event_id,
            stage=payload.stage,
            device_id=device.device_id,
            # Calcula a hora do evento usando a hora de receção e a idade monotónica do recetor.
            occurred_at=received_at - timedelta(milliseconds=payload.age_ms),
            received_at=received_at,
            payload=payload.model_dump(mode="json", by_alias=True),
        )
        session.add(event)
        try:
            session.commit()
        except IntegrityError:
            # Uma tentativa concorrente pode ter inserido esta chave composta após a consulta inicial.
            session.rollback()
            existing = session.get(DeviceEvent, (payload.event_id, payload.stage))
            if existing is None:
                raise
            if existing.device_id != device.device_id:
                raise HTTPException(
                    status_code=409,
                    detail="event_id already belongs to another device.",
                )
            return EventReceipt(duplicate=True)
        return EventReceipt(duplicate=False)

    @app.post("/v1/heartbeat")
    def receive_heartbeat(
        payload: HeartbeatPayload,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> dict[str, int]:
        """Guarda o estado mais recente e devolve o intervalo entre sinais de vida."""
        check_content_encoding(request)
        device = authenticate_device(payload.device_id, credentials, session)
        device.last_seen = datetime.now(timezone.utc)
        device.last_heartbeat = payload.model_dump(mode="json", by_alias=True)
        # Um novo sinal de vida invalida qualquer estado offline registado anteriormente.
        device.offline_notified = False
        session.commit()
        return {"heartbeat_interval_s": device.heartbeat_interval_s}

    return app


# O Uvicorn importa esta aplicação ASGI através de backend.app.main:app.
app = create_app()
