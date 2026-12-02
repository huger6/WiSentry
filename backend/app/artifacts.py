"""Modelos e firmwares que a app pode instalar. Os ficheiros ficam numa pasta do servidor."""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import struct

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import Artifact


ARTIFACT_DIR_ENV = "WISENTRY_ARTIFACT_DIR"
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


def artifact_dir() -> Path:
    """Pasta dos ficheiros, definida no ambiente do servidor."""
    value = os.environ.get(ARTIFACT_DIR_ENV)
    if not value:
        raise RuntimeError(f"Set {ARTIFACT_DIR_ENV} to the folder of models and firmwares.")
    return Path(value)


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
            metadata = json.loads(payload)
            found = metadata.get("rooms") if isinstance(metadata, dict) else None
            rooms = [str(room) for room in found] if isinstance(found, list) else []
        offset += 8 + (length + 3) // 4 * 4
    if name is None:
        raise ValueError("this model package has no identity")
    return ArtifactInfo(_check_name(name), rooms)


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


def add_artifact(
    session: Session,
    kind: str,
    data: bytes,
    folder: Path,
    notes: str = "",
    replace: bool = False,
) -> Artifact:
    """Valida o ficheiro, copia-o para a pasta e regista-o."""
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

    # O nome vem do conteúdo, por isso nunca é um caminho escolhido por alguém.
    path = f"{digest}{SUFFIX[kind]}"
    folder.mkdir(parents=True, exist_ok=True)
    partial = folder / f"{path}.part"
    partial.write_bytes(data)
    partial.replace(folder / path)  # A API nunca vê um ficheiro incompleto.

    if artifact is None:
        artifact = Artifact(kind=kind, name=info.name)
        session.add(artifact)
    artifact.sha256 = digest
    artifact.size = len(data)
    artifact.path = path
    artifact.rooms = info.rooms
    artifact.notes = notes
    session.commit()
    return artifact


def list_artifacts(session: Session, kind: str) -> list[Artifact]:
    """Artefactos de um tipo, do mais recente para o mais antigo."""
    return list(
        session.scalars(
            select(Artifact)
            .where(Artifact.kind == kind)
            .order_by(Artifact.created_at.desc(), Artifact.name)
        )
    )


def artifact_file(session: Session, kind: str, name: str) -> tuple[Artifact, Path] | None:
    """Registo e caminho de um ficheiro, ou None quando não existe."""
    artifact = session.get(Artifact, (kind, name))
    if artifact is None:
        return None
    path = artifact_dir() / artifact.path
    return (artifact, path) if path.is_file() else None
