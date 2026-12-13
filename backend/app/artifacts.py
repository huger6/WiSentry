"""Modelos e firmwares que a app pode instalar. Os ficheiros ficam na base de dados.

Cada modelo traz também onde foi treinado e como se portou em cada sala (model_details e
model_rooms), e as salas de treino ficam em training_rooms, para se escolher um modelo pelo
tamanho da sala (model_choice.py).
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import math
import re
import struct

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.models import Artifact, ArtifactContent, ModelDetails, ModelRoom, TrainingRoom
from ml_pipeline.shared.rooms import current_room_name, parse_rooms, room_area


KIND_MODEL = "model"
KIND_FIRMWARE = "firmware"
FIRMWARE_PROJECT = "wisentry_detector_ble"

# Limites do recetor: partição do modelo e tamanho de cada posição de firmware.
MAX_SIZE = {KIND_MODEL: 0x40000, KIND_FIRMWARE: 0x1C0000}
SUFFIX = {KIND_MODEL: ".wsm", KIND_FIRMWARE: ".bin"}
NAME_PATTERN = re.compile(r"[A-Za-z0-9._+-]{1,64}")

_WSM_HEADER_SIZE = 32
_WSM_SECTION_IDENTITY = 1
_WSM_SECTION_METADATA = 2
_ESP32C5_CHIP_ID = 0x17
_APP_DESCRIPTION_OFFSET = 32
_APP_DESCRIPTION_MAGIC = 0xABCD5432


@dataclass(frozen=True)
class ArtifactInfo:
    """O que se lê de dentro de um ficheiro válido."""

    name: str
    rooms: list[str]
    # Secção METADATA de um modelo (docs/model_package.md); vazia num firmware.
    metadata: dict = field(default_factory=dict)


def _check_name(name: str) -> str:
    if not NAME_PATTERN.fullmatch(name):
        raise ValueError(f"unsupported name: {name!r}")
    return name


def read_model(data: bytes) -> ArtifactInfo:
    """Confirma um pacote .wsm (docs/model_package.md) e lê o ID e as salas de treino."""
    if len(data) < 64 or data[:4] != b"WSMP":
        raise ValueError("this is not a model package (.wsm)")
    if (
        struct.unpack_from("<I", data, 8)[0] != len(data)
        or hashlib.sha256(data[:-32]).digest() != data[-32:]
    ):
        raise ValueError("this model package is damaged or incomplete")

    name = None
    rooms: list[str] = []
    metadata: dict = {}
    offset, end = _WSM_HEADER_SIZE, len(data) - 32
    for _ in range(struct.unpack_from("<H", data, 12)[0]):
        if offset + 8 > end:
            raise ValueError("this model package has a truncated section")
        kind, length = struct.unpack_from("<HxxI", data, offset)
        payload = data[offset + 8 : offset + 8 + length]
        if offset + 8 + length > end:
            raise ValueError("this model package has a truncated section")
        if kind == _WSM_SECTION_IDENTITY and payload:
            name = payload[1 : 1 + payload[0]].decode("ascii", errors="replace")
        elif kind == _WSM_SECTION_METADATA:
            found = json.loads(payload)
            metadata = found if isinstance(found, dict) else {}
            found = metadata.get("rooms")
            # Os pacotes exportados antes de 2026-12-12 têm os nomes antigos das salas.
            rooms = [current_room_name(str(room)) for room in found] if isinstance(found, list) else []
        offset += 8 + (length + 3) // 4 * 4
    if name is None:
        raise ValueError("this model package has no identity")
    return ArtifactInfo(_check_name(name), rooms, metadata)


def read_firmware(data: bytes) -> ArtifactInfo:
    """Confirma uma imagem do detector_ble para o ESP32-C5 e lê a versão."""
    if len(data) < _APP_DESCRIPTION_OFFSET + 256 or data[0] != 0xE9:
        raise ValueError("this is not an ESP32 firmware image (.bin)")
    if struct.unpack_from("<H", data, 12)[0] != _ESP32C5_CHIP_ID:
        raise ValueError("this firmware is not for the ESP32-C5")
    if struct.unpack_from("<I", data, _APP_DESCRIPTION_OFFSET)[0] != _APP_DESCRIPTION_MAGIC:
        raise ValueError(f"this is not the application: use {FIRMWARE_PROJECT}.bin")

    def text(offset: int) -> str:
        raw = data[_APP_DESCRIPTION_OFFSET + offset :][:32]
        return raw.split(b"\0", 1)[0].decode("utf-8", errors="replace")

    project = text(48)
    if project != FIRMWARE_PROJECT:
        raise ValueError(
            f"this image is {project or 'unknown'}: the receiver only accepts {FIRMWARE_PROJECT}"
        )
    return ArtifactInfo(_check_name(text(16)), [])


def save_training_rooms(session: Session, data: object) -> list[TrainingRoom]:
    """Guarda as salas de dataset/rooms.json (já lido) como salas de treino, sem fazer commit.

    Lança RoomError se o ficheiro tiver erros. As salas que já não estão no ficheiro ficam, porque
    os modelos publicados podem ter sido treinados nelas.
    """
    rooms = parse_rooms(data)
    saved = []
    for name, room in rooms.items():
        item = session.get(TrainingRoom, name) or TrainingRoom(room=name)
        item.kind = room.kind
        item.width_m, item.depth_m = room.size
        item.area_m2 = room_area(room)
        item.ceiling_m = room.ceiling
        item.description = data["rooms"][name]
        item.updated_at = datetime.now(timezone.utc)
        session.add(item)
        saved.append(item)
    session.flush()
    return saved


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def _integer(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _text(value: object, size: int) -> str | None:
    return value[:size] if isinstance(value, str) and value else None


def _moment(value: object) -> datetime | None:
    """Hora de treino do model card. Sem fuso horário é a de Portugal no inverno, UTC."""
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _save_model_details(
    session: Session, artifact: Artifact, metadata: dict, catalog: dict
) -> list[str]:
    """Guarda como e onde o modelo foi treinado. Devolve as salas que não são salas de treino."""
    details = session.get(ModelDetails, (KIND_MODEL, artifact.name))
    if details is None:
        details = ModelDetails(kind=KIND_MODEL, name=artifact.name)
        session.add(details)
    cv = catalog.get("cv") if isinstance(catalog.get("cv"), dict) else {}
    details.run_id = _text(metadata.get("run_id"), 64)
    details.arch = _text(metadata.get("arch"), 32)
    details.split = _text(catalog.get("split") or metadata.get("split"), 16)
    details.trained_at = _moment(catalog.get("trained"))
    git = metadata.get("git") if isinstance(metadata.get("git"), dict) else {}
    details.code_version = _text(catalog.get("code") or git.get("commit"), 40)
    threshold = catalog.get("threshold", metadata.get("threshold"))
    details.threshold = _number(threshold)
    distilled = catalog.get("distilled")
    details.distilled = distilled if isinstance(distilled, bool) else None
    details.seeds = _integer(catalog.get("seeds"))
    details.captures = _integer(catalog.get("captures"))
    details.fall_captures = _integer(catalog.get("fall_captures"))
    details.cv_fall_recall = _number(cv.get("fall_recall"))
    details.cv_false_alarms_per_hour = _number(cv.get("false_alarms_per_hour"))
    details.details = catalog
    session.flush()  # As salas referem-se a este registo.

    session.execute(
        delete(ModelRoom).where(ModelRoom.kind == KIND_MODEL, ModelRoom.name == artifact.name)
    )
    known = set(
        session.scalars(select(TrainingRoom.room).where(TrainingRoom.room.in_(artifact.rooms)))
    )
    found = catalog.get("rooms") if isinstance(catalog.get("rooms"), dict) else {}
    found = {current_room_name(str(name)): entry for name, entry in found.items()}
    unknown = []
    for room in artifact.rooms:
        if room not in known:
            unknown.append(room)
            continue
        entry = found.get(room) if isinstance(found.get(room), dict) else {}
        room_cv = entry.get("cv") if isinstance(entry.get("cv"), dict) else {}
        setups = entry.get("setups") if isinstance(entry.get("setups"), dict) else {}
        session.add(
            ModelRoom(
                kind=KIND_MODEL,
                name=artifact.name,
                room=room,
                captures=_integer(entry.get("captures")),
                fall_captures=_integer(entry.get("fall_captures")),
                setups={str(key): value for key, value in setups.items() if _integer(value)},
                data_fingerprint=_text(entry.get("data"), 64),
                cv_fall_events=_integer(room_cv.get("fall_events")),
                cv_fall_recall=_number(room_cv.get("fall_recall")),
                cv_state_hours=_number(room_cv.get("state_hours")),
                cv_false_alarms_per_hour=_number(room_cv.get("false_alarms_per_hour")),
            )
        )
    return unknown


@dataclass(frozen=True)
class Published:
    """Resultado de uma publicação."""

    artifact: Artifact
    # Salas de treino do modelo que não estão em training_rooms, e por isso não contam na escolha.
    unknown_rooms: list[str] = field(default_factory=list)


def publish(
    session: Session,
    kind: str,
    data: bytes,
    notes: str = "",
    replace: bool = False,
    details: dict | None = None,
) -> Published:
    """Valida o ficheiro e guarda-o na base de dados, com os detalhes de um modelo.

    ``details`` é o bloco "catalog" dos metadados (docs/model_package.md). Por omissão lê-se do
    próprio pacote; os pacotes exportados antes dele existir recebem-no à parte.
    """
    if kind not in MAX_SIZE:
        raise ValueError(f"unknown kind: {kind}")
    if len(data) > MAX_SIZE[kind]:
        raise ValueError(f"the file is larger than the receiver accepts ({MAX_SIZE[kind]} bytes)")
    if len(notes) > 512:
        raise ValueError("notes must have at most 512 characters")
    info = read_model(data) if kind == KIND_MODEL else read_firmware(data)
    digest = hashlib.sha256(data).hexdigest()

    artifact = session.get(Artifact, (kind, info.name))
    if artifact is not None and artifact.sha256 != digest and not replace:
        raise ValueError(f"{kind} {info.name} already exists with other content (use --replace)")

    if artifact is None:
        artifact = Artifact(kind=kind, name=info.name)
        session.add(artifact)
    catalog = details if details is not None else info.metadata.get("catalog")
    catalog = catalog if isinstance(catalog, dict) else {}
    found = catalog.get("rooms")
    artifact.sha256 = digest
    artifact.size = len(data)
    # Um pacote sem a lista de salas ainda pode trazê-las no catálogo.
    artifact.rooms = info.rooms or (
        sorted(current_room_name(str(room)) for room in found) if isinstance(found, dict) else []
    )
    artifact.notes = notes
    session.flush()  # O ficheiro refere-se a este registo.
    content = session.get(ArtifactContent, (kind, info.name))
    if content is None:
        session.add(ArtifactContent(kind=kind, name=info.name, content=data))
    else:
        content.content = data
    unknown = (
        _save_model_details(session, artifact, info.metadata, catalog)
        if kind == KIND_MODEL
        else []
    )
    session.commit()  # Registo, ficheiro e detalhes juntos: a API nunca vê um sem o outro.
    return Published(artifact, unknown)


def add_artifact(
    session: Session,
    kind: str,
    data: bytes,
    notes: str = "",
    replace: bool = False,
    details: dict | None = None,
) -> Artifact:
    """Valida o ficheiro e guarda-o na base de dados."""
    return publish(session, kind, data, notes, replace, details).artifact


def remove_artifact(session: Session, kind: str, name: str) -> bool:
    """Apaga um modelo ou firmware publicado, com o ficheiro e os detalhes. Devolve se existia."""
    artifact = session.get(Artifact, (kind, name))
    if artifact is None:
        return False
    # Apaga tudo explicitamente: o SQLite dos testes não aplica o ON DELETE CASCADE.
    for table in (ModelRoom, ModelDetails, ArtifactContent):
        session.execute(delete(table).where(table.kind == kind, table.name == name))
    session.delete(artifact)
    session.commit()
    return True


def list_artifacts(session: Session, kind: str) -> list[Artifact]:
    """Artefactos de um tipo que se podem transferir, do mais recente para o mais antigo."""
    return list(
        session.scalars(
            select(Artifact)
            .join(
                ArtifactContent,
                (ArtifactContent.kind == Artifact.kind)
                & (ArtifactContent.name == Artifact.name),
            )
            .where(Artifact.kind == kind)
            .order_by(Artifact.created_at.desc(), Artifact.name)
        )
    )


def artifact_file(session: Session, kind: str, name: str) -> tuple[Artifact, bytes] | None:
    """Registo e conteúdo de um ficheiro, ou None quando não existe."""
    artifact = session.get(Artifact, (kind, name))
    content = session.get(ArtifactContent, (kind, name))
    if artifact is None or content is None:
        return None
    return artifact, content.content
