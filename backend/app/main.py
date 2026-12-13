"""API HTTP do WiSentry que recebe eventos e sinais de vida dos recetores."""

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import hmac
from typing import Any, Callable, Iterator

from fastapi import Body, Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from starlette.middleware import Middleware
from starlette.responses import JSONResponse, Response

from backend.app.alerts import list_alerts
from backend.app.artifacts import (
    KIND_FIRMWARE,
    KIND_MODEL,
    SUFFIX,
    artifact_file,
    list_artifacts,
)
from backend.app.database import check_schema, create_database_engine
from backend.app.device_claims import (
    CLAIM_WINDOW,
    ClaimNotAllowedError,
    ClaimRateLimitError,
    activate_claim,
    create_claim,
    hash_secret,
    unlink_device,
)
from backend.app.device_rooms import get_room, save_room
from backend.app.model_choice import (
    MAX_FALSE_ALARMS_PER_HOUR,
    SIMILAR_SIZE,
    Candidate,
    current_models,
    load_candidates,
    recommend,
    size_of,
)
from backend.app.models import (
    Caregiver,
    CaregiverDevice,
    CaregiverFcmToken,
    Device,
    DeviceEvent,
)
from backend.app.notifications import enqueue_event_notification
from backend.app.caregiver_auth import verify_firebase_id_token
from backend.app.schemas import (
    AlertSummary,
    CaregiverIdentity,
    CaregiverDeviceSummary,
    CaregiverUpdate,
    OtherCaregiver,
    DeviceClaimReceipt,
    DeviceClaimRequest,
    DeviceUpdate,
    EventPayload,
    EventReceipt,
    FcmTokenReceipt,
    FcmTokenRegistration,
    FirmwareSummary,
    HeartbeatPayload,
    ModelCandidate,
    ModelRecommendation,
    ModelResult,
    ModelSummary,
    ModelTrainingRoom,
    RoomDescription,
    TrainingRoomMatch,
)
from ml_pipeline.shared.rooms import RoomError, parse_description

CaregiverTokenVerifier = Callable[[str], dict[str, object]]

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

    presented_hash = hash_secret(credentials.credentials)
    device = session.get(Device, payload_device_id)
    # A comparação em tempo constante evita revelar quantos caracteres do hash coincidem.
    if device is not None and hmac.compare_digest(device.token_hash, presented_hash):
        return device

    # Um recetor acabado de configurar usa pela primeira vez o token de um registo pendente.
    device = activate_claim(session, payload_device_id, presented_hash)
    if device is None:
        # Outro pedido do mesmo recetor pode ter ativado o registo entretanto.
        session.expire_all()
        device = session.get(Device, payload_device_id)
        if device is None or not hmac.compare_digest(device.token_hash, presented_hash):
            raise HTTPException(status_code=401, detail="Invalid device credentials.")
    return device


def authenticate_caregiver(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None,
) -> CaregiverIdentity:
    """Valida o ID token Firebase e extrai a identidade estável do cuidador."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="É necessário um token Bearer de cuidador.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    verifier: CaregiverTokenVerifier = request.app.state.caregiver_token_verifier
    claims = verifier(credentials.credentials)
    uid = claims.get("uid")
    if not isinstance(uid, str) or not uid:
        raise HTTPException(status_code=401, detail="Token de cuidador inválido.")
    email = claims.get("email")
    name = claims.get("name")
    # Um nome vazio conta como ausente; o corte respeita o tamanho da coluna.
    name = name.strip()[:128] or None if isinstance(name, str) else None
    return CaregiverIdentity(
        uid=uid, email=email if isinstance(email, str) else None, name=name
    )


def get_or_create_caregiver(
    session: Session,
    identity: CaregiverIdentity,
) -> Caregiver:
    """Cria o perfil local após autenticação e tolera dois primeiros acessos simultâneos."""
    caregiver = session.get(Caregiver, identity.uid)
    if caregiver is None:
        caregiver = Caregiver(
            uid=identity.uid, email=identity.email, name=identity.name
        )
        session.add(caregiver)
        try:
            session.flush()
        except IntegrityError:
            session.rollback()
            caregiver = session.get(Caregiver, identity.uid)
            if caregiver is None:
                raise
    else:
        if caregiver.email != identity.email:
            caregiver.email = identity.email
        # Um token antigo, emitido antes de o nome existir, não pode apagar o nome guardado.
        if identity.name is not None and caregiver.name != identity.name:
            caregiver.name = identity.name
    return caregiver


def model_summary(candidate: Candidate, current: set[str]) -> dict[str, Any]:
    """Campos de ModelSummary de um modelo publicado, com os detalhes que tiver."""
    artifact, details = candidate.artifact, candidate.details
    summary: dict[str, Any] = {
        "model_id": artifact.name,
        "sha256": artifact.sha256,
        "size": artifact.size,
        "rooms": artifact.rooms,
        "notes": artifact.notes,
        "created_at": artifact.created_at,
        "current": artifact.name in current,
        "training_rooms": [
            ModelTrainingRoom(
                room=entry.room,
                captures=entry.captures,
                fall_captures=entry.fall_captures,
                setups=entry.setups,
                fall_recall=entry.cv_fall_recall,
                false_alarms_per_hour=entry.cv_false_alarms_per_hour,
            )
            for entry in sorted(candidate.rooms.values(), key=lambda entry: entry.room)
        ],
    }
    if details is not None:
        summary.update(
            run_id=details.run_id,
            trained_at=details.trained_at,
            code_version=details.code_version,
            threshold=details.threshold,
            split=details.split,
            distilled=details.distilled,
            captures=details.captures,
            fall_recall=details.cv_fall_recall,
            false_alarms_per_hour=details.cv_false_alarms_per_hour,
        )
    return summary


def check_content_encoding(request: Request) -> None:
    """Impõe o requisito do contrato de que o corpo JSON não seja comprimido."""
    if request.headers.get("content-encoding", "identity").lower() != "identity":
        raise HTTPException(
            status_code=415, detail="Compressed request bodies are not supported."
        )


def create_app(
    engine: Engine | None = None,
    caregiver_token_verifier: CaregiverTokenVerifier = verify_firebase_id_token,
) -> FastAPI:
    """Cria a API; um engine injetado permite testar sem depender do PostgreSQL."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app_engine = engine or create_database_engine()
        # As tabelas vêm dos scripts SQL. Falha no arranque se a base de dados estiver
        # indisponível ou se faltar correr algum script.
        check_schema(app_engine)
        app.state.engine = app_engine
        app.state.session_factory = sessionmaker(
            bind=app_engine, expire_on_commit=False
        )
        app.state.caregiver_token_verifier = caregiver_token_verifier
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

    @app.get("/v1/caregivers/me", response_model=CaregiverIdentity)
    def get_current_caregiver(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> CaregiverIdentity:
        """Confirma o token, sincroniza o perfil e devolve a identidade do cuidador."""
        identity = authenticate_caregiver(request, credentials)
        caregiver = get_or_create_caregiver(session, identity)
        session.commit()
        return CaregiverIdentity(
            uid=caregiver.uid,
            email=caregiver.email,
            name=caregiver.name,
            phone=caregiver.phone,
        )

    @app.patch("/v1/caregivers/me", response_model=CaregiverIdentity)
    def update_current_caregiver(
        payload: CaregiverUpdate,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> CaregiverIdentity:
        """Guarda o número do cuidador, para os outros cuidadores lhe poderem ligar."""
        identity = authenticate_caregiver(request, credentials)
        caregiver = get_or_create_caregiver(session, identity)
        caregiver.phone = payload.phone
        session.commit()
        return CaregiverIdentity(
            uid=caregiver.uid,
            email=caregiver.email,
            name=caregiver.name,
            phone=caregiver.phone,
        )

    @app.get(
        "/v1/caregivers/me/devices",
        response_model=list[CaregiverDeviceSummary],
    )
    def list_caregiver_devices(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> list[CaregiverDeviceSummary]:
        """Lista apenas os dispositivos associados ao cuidador autenticado."""
        identity = authenticate_caregiver(request, credentials)
        devices = session.scalars(
            select(Device)
            .join(CaregiverDevice, CaregiverDevice.device_id == Device.device_id)
            .where(CaregiverDevice.caregiver_uid == identity.uid)
            .order_by(Device.room_name, Device.device_id)
        ).all()
        # Os outros cuidadores de cada recetor, numa só consulta.
        others: dict[str, list[OtherCaregiver]] = {}
        for device_id, name, phone in session.execute(
            select(CaregiverDevice.device_id, Caregiver.name, Caregiver.phone)
            .join(Caregiver, Caregiver.uid == CaregiverDevice.caregiver_uid)
            .where(
                CaregiverDevice.device_id.in_([d.device_id for d in devices]),
                CaregiverDevice.caregiver_uid != identity.uid,
            )
            .order_by(Caregiver.name, Caregiver.uid)
        ):
            others.setdefault(device_id, []).append(
                OtherCaregiver(name=name, phone=phone)
            )
        return [
            CaregiverDeviceSummary(
                device_id=device.device_id,
                room_id=device.room_id,
                room_name=device.room_name,
                last_seen=device.last_seen,
                last_heartbeat=device.last_heartbeat,
                other_caregivers=others.get(device.device_id, []),
            )
            for device in devices
        ]

    @app.get("/v1/caregivers/me/alerts", response_model=list[AlertSummary])
    def list_caregiver_alerts(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> list[AlertSummary]:
        """Histórico de alertas, para os que não chegaram por notificação."""
        identity = authenticate_caregiver(request, credentials)
        return list_alerts(session, identity.uid)

    @app.post(
        "/v1/caregivers/me/devices",
        response_model=DeviceClaimReceipt,
        status_code=201,
    )
    def claim_device(
        payload: DeviceClaimRequest,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> DeviceClaimReceipt:
        """Cria um registo pendente; o recetor ativa-o quando usar o token pela primeira vez."""
        identity = authenticate_caregiver(request, credentials)
        caregiver = get_or_create_caregiver(session, identity)
        session.commit()
        try:
            token, expires_at = create_claim(
                session,
                caregiver,
                payload.device_id,
                payload.room_id,
                payload.room_name,
                payload.label_proof,
            )
        except ClaimRateLimitError:
            raise HTTPException(
                status_code=429,
                detail="Demasiados registos na última hora. Tente mais tarde.",
                headers={"Retry-After": str(int(CLAIM_WINDOW.total_seconds()))},
            )
        except ClaimNotAllowedError:
            raise HTTPException(
                status_code=403,
                detail=(
                    "Este recetor já está registado e o código da etiqueta não confere. "
                    "Peça ao administrador para o libertar."
                ),
            )
        return DeviceClaimReceipt(
            device_id=payload.device_id, device_token=token, expires_at=expires_at
        )

    def check_linked(
        session: Session, identity: CaregiverIdentity, device_id: str
    ) -> None:
        """Um recetor de outra pessoa responde como se não existisse."""
        if session.get(CaregiverDevice, (identity.uid, device_id)) is None:
            raise HTTPException(status_code=404, detail="Device not found.")

    @app.patch("/v1/caregivers/me/devices/{device_id}", status_code=204)
    def update_caregiver_device(
        device_id: str,
        payload: DeviceUpdate,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> None:
        """Muda o nome da sala de um recetor associado ao cuidador."""
        identity = authenticate_caregiver(request, credentials)
        check_linked(session, identity, device_id)
        session.get(Device, device_id).room_name = payload.room_name
        session.commit()

    @app.delete("/v1/caregivers/me/devices/{device_id}", status_code=204)
    def unlink_caregiver_device(
        device_id: str,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> None:
        """Remove só a associação deste cuidador; os outros continuam a receber alertas."""
        identity = authenticate_caregiver(request, credentials)
        if not unlink_device(session, identity.uid, device_id):
            raise HTTPException(status_code=404, detail="Device not found.")

    @app.get(
        "/v1/caregivers/me/devices/{device_id}/room", response_model=RoomDescription
    )
    def get_device_room(
        device_id: str,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> RoomDescription:
        """Sala descrita na app para este recetor."""
        identity = authenticate_caregiver(request, credentials)
        check_linked(session, identity, device_id)
        room = get_room(session, device_id)
        return RoomDescription(
            description=None if room is None else room.description,
            updated_at=None if room is None else room.updated_at,
        )

    @app.put(
        "/v1/caregivers/me/devices/{device_id}/room", response_model=RoomDescription
    )
    def save_device_room(
        device_id: str,
        request: Request,
        payload: Any = Body(),
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> RoomDescription:
        """Guarda a sala descrita na app, substituindo a anterior."""
        identity = authenticate_caregiver(request, credentials)
        check_linked(session, identity, device_id)
        try:
            room = save_room(session, device_id, payload)
        except RoomError as error:
            raise HTTPException(status_code=422, detail=str(error)[:1000])
        return RoomDescription(
            description=room.description, updated_at=room.updated_at
        )

    @app.get("/v1/models", response_model=list[ModelSummary])
    def list_models(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> list[ModelSummary]:
        """Modelos que a app pode instalar num recetor, com onde foram treinados."""
        authenticate_caregiver(request, credentials)
        candidates = load_candidates(session)
        current = current_models(candidates)
        return [ModelSummary(**model_summary(item, current)) for item in candidates]

    @app.post("/v1/models/recommendation", response_model=ModelRecommendation)
    def recommend_model(
        request: Request,
        payload: Any = Body(),
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> ModelRecommendation:
        """O modelo para uma sala, escolhido pelo tamanho dela. O corpo é a descrição da sala."""
        authenticate_caregiver(request, credentials)
        try:
            room, _setup = parse_description(payload)
        except RoomError as error:
            raise HTTPException(status_code=422, detail=str(error)[:1000])
        choice = recommend(session, size_of(room))
        candidates = [
            ModelCandidate(
                **model_summary(item, choice.current),
                result=ModelResult(
                    room=choice.room,
                    fall_recall=item.result(choice.room)[0],
                    false_alarms_per_hour=item.result(choice.room)[1],
                ),
            )
            for item in choice.ranked
        ]
        return ModelRecommendation(
            width_m=choice.size.width,
            depth_m=choice.size.depth,
            area_m2=choice.size.area,
            basis=choice.basis,
            room=choice.room,
            max_size_difference=SIMILAR_SIZE,
            max_false_alarms_per_hour=MAX_FALSE_ALARMS_PER_HOUR,
            training_rooms=[
                TrainingRoomMatch(
                    room=match.room.room,
                    kind=match.room.kind,
                    width_m=match.room.width_m,
                    depth_m=match.room.depth_m,
                    area_m2=match.room.area_m2,
                    size_difference=match.difference,
                    similar=match.similar,
                )
                for match in choice.rooms
            ],
            model=candidates[0] if candidates else None,
            alternatives=candidates[1:],
        )

    @app.get("/v1/firmware", response_model=list[FirmwareSummary])
    def list_firmware(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> list[FirmwareSummary]:
        """Versões do firmware detector_ble que a app pode instalar."""
        authenticate_caregiver(request, credentials)
        return [
            FirmwareSummary(
                version=item.name,
                sha256=item.sha256,
                size=item.size,
                notes=item.notes,
                created_at=item.created_at,
            )
            for item in list_artifacts(session, KIND_FIRMWARE)
        ]

    def send_artifact(session: Session, kind: str, name: str) -> Response:
        found = artifact_file(session, kind, name)
        if found is None:
            raise HTTPException(status_code=404, detail="File not found.")
        artifact, content = found
        # O nome só tem letras, números e ._+- (NAME_PATTERN).
        filename = f"{artifact.name}{SUFFIX[kind]}"
        return Response(
            content,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "X-Content-SHA256": artifact.sha256,
            },
        )

    @app.get("/v1/models/{model_id}/file")
    def download_model(
        model_id: str,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> Response:
        """Conteúdo de um modelo (.wsm)."""
        authenticate_caregiver(request, credentials)
        return send_artifact(session, KIND_MODEL, model_id)

    @app.get("/v1/firmware/{version}/file")
    def download_firmware(
        version: str,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> Response:
        """Conteúdo de um firmware (.bin)."""
        authenticate_caregiver(request, credentials)
        return send_artifact(session, KIND_FIRMWARE, version)

    @app.post(
        "/v1/caregivers/me/fcm-tokens",
        response_model=FcmTokenReceipt,
        status_code=201,
    )
    def register_caregiver_fcm_token(
        payload: FcmTokenRegistration,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> FcmTokenReceipt:
        """Guarda ou atualiza o token FCM da instalação da app autenticada."""
        identity = authenticate_caregiver(request, credentials)
        get_or_create_caregiver(session, identity)

        token_record = session.scalar(
            select(CaregiverFcmToken).where(CaregiverFcmToken.token == payload.token)
        )
        if token_record is None:
            token_record = CaregiverFcmToken(
                caregiver_uid=identity.uid,
                token=payload.token,
            )
            session.add(token_record)
        else:
            # Um token renovado ou reutilizado passa a pertencer à conta que o registou.
            token_record.caregiver_uid = identity.uid
            token_record.active = True
            token_record.updated_at = datetime.now(timezone.utc)
        try:
            session.commit()
        except IntegrityError:
            # Uma renovação concorrente do mesmo token não deve devolver erro à app.
            session.rollback()
            get_or_create_caregiver(session, identity)
            token_record = session.scalar(
                select(CaregiverFcmToken).where(
                    CaregiverFcmToken.token == payload.token
                )
            )
            if token_record is None:
                raise
            token_record.caregiver_uid = identity.uid
            token_record.active = True
            token_record.updated_at = datetime.now(timezone.utc)
            session.commit()
        return FcmTokenReceipt(token_id=token_record.token_id)

    @app.delete(
        "/v1/caregivers/me/fcm-tokens/{token_id}",
        status_code=204,
    )
    def delete_caregiver_fcm_token(
        token_id: str,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
        session: Session = Depends(get_session),
    ) -> None:
        """Remove apenas um token FCM pertencente ao cuidador autenticado."""
        identity = authenticate_caregiver(request, credentials)
        token_record = session.get(CaregiverFcmToken, token_id)
        if token_record is None or token_record.caregiver_uid != identity.uid:
            raise HTTPException(status_code=404, detail="FCM token not found.")
        session.delete(token_record)
        session.commit()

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
        # Bloquear o dispositivo antes de consultar e inserir serializa os pedidos
        # concorrentes. Fazê-lo depois da inserção podia causar deadlock no PostgreSQL.
        locked_device = session.scalar(
            select(Device)
            .where(Device.device_id == device.device_id)
            .with_for_update()
        )
        if locked_device is None:
            raise HTTPException(status_code=401, detail="Invalid device credentials.")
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
            payload=payload.to_storage(),
        )
        try:
            session.add(event)
            # A fila fica na mesma transação do evento para não perder alertas após reinícios.
            enqueue_event_notification(
                session=session,
                device=locked_device,
                event_id=payload.event_id,
                stage=payload.stage,
                room_id=locked_device.room_id,
                room_name=locked_device.room_name,
                occurred_at=event.occurred_at,
                severity=payload.severity,
            )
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
        device.last_heartbeat = payload.to_storage()
        # Um novo sinal de vida invalida qualquer estado offline registado anteriormente.
        device.offline_notified = False
        session.commit()
        return {"heartbeat_interval_s": device.heartbeat_interval_s}

    return app


# O Uvicorn importa esta aplicação ASGI através de backend.app.main:app.
app = create_app()
