"""Escolha do modelo para uma sala pelo tamanho dela (docs/rooms.md, "Choosing a model").

1. **Sala de treino mais parecida.** Compara-se o lado menor da sala com o lado menor de cada sala
   de treino, e o maior com o maior, em proporção. Conta como parecida se nenhum dos dois diferir
   mais de 25 %.
2. **Com uma sala parecida**, escolhe-se entre os modelos atuais treinados nela o que se portou
   melhor nas capturas dessa sala: o que detetou mais quedas com até 10 falsos alarmes por hora; se
   nenhum ficou abaixo disso, o que deu menos falsos alarmes.
3. **Sem nenhuma parecida**, escolhe-se pela mesma regra, com os resultados em todas as salas, entre
   os modelos atuais treinados em mais salas: o modelo geral.

Um modelo é **atual** quando, em cada uma das suas salas, foi treinado com as mesmas capturas e o
mesmo código (commit) do modelo de referência dessa sala: o que tem mais capturas dela e, entre
esses, o mais recente. Os modelos antigos, de rondas de treino anteriores ou com menos dados, nunca
são escolhidos. Os atuais foram testados nas mesmas capturas, por isso os resultados comparam-se.
Os de split "room" também ficam de fora: os resultados por sala deles são de salas que não viram.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.artifacts import KIND_MODEL, list_artifacts
from backend.app.models import Artifact, ModelDetails, ModelRoom, TrainingRoom
from ml_pipeline.shared.rooms import Room, room_area

# Cada lado pode ser até 25 % maior ou menor do que o da sala de treino.
SIMILAR_SIZE = math.log(1.25)
# Falsos alarmes por hora de atividade (capturas sem quedas) de um modelo que ainda conta como bom:
# o ponto de referência dos relatórios de treino.
MAX_FALSE_ALARMS_PER_HOUR = 10.0
_OLDEST = datetime.min.replace(tzinfo=timezone.utc)

BASIS_SIMILAR_ROOM = "similar_room"
BASIS_GENERAL = "general"
BASIS_NONE = "none"


@dataclass(frozen=True)
class Size:
    """Medidas de uma sala, em metros."""

    width: float
    depth: float
    area: float

    @property
    def sides(self) -> tuple[float, float]:
        return min(self.width, self.depth), max(self.width, self.depth)


def size_of(room: Room) -> Size:
    return Size(room.size[0], room.size[1], room_area(room))


def size_difference(a: Size, b: Size) -> float:
    """0 com os mesmos lados; ln(1,25) ≈ 0,22 quando um dos lados difere 25 %."""
    return max(abs(math.log(x / y)) for x, y in zip(a.sides, b.sides))


def _aware(moment: datetime | None) -> datetime:
    # O SQLite devolve as horas sem fuso; o PostgreSQL com.
    if moment is None:
        return _OLDEST
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


@dataclass
class Candidate:
    """Um modelo publicado, com os detalhes e as salas onde foi treinado."""

    artifact: Artifact
    details: ModelDetails | None
    rooms: dict[str, ModelRoom] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.artifact.name

    @property
    def trained_at(self) -> datetime:
        return _aware(self.details.trained_at if self.details else None)

    @property
    def code_version(self) -> str | None:
        return self.details.code_version if self.details else None

    def result(self, room: str | None) -> tuple[float | None, float | None]:
        """Quedas detetadas e falsos alarmes por hora numa sala, ou em todas (None)."""
        if room is None:
            if self.details is None:
                return None, None
            return self.details.cv_fall_recall, self.details.cv_false_alarms_per_hour
        entry = self.rooms.get(room)
        if entry is None:
            return None, None
        return entry.cv_fall_recall, entry.cv_false_alarms_per_hour


def load_candidates(session: Session) -> list[Candidate]:
    """Todos os modelos que se podem transferir, do mais recente para o mais antigo."""
    artifacts = list_artifacts(session, KIND_MODEL)
    details = {
        item.name: item
        for item in session.scalars(select(ModelDetails).where(ModelDetails.kind == KIND_MODEL))
    }
    rooms: dict[str, dict[str, ModelRoom]] = defaultdict(dict)
    for entry in session.scalars(select(ModelRoom).where(ModelRoom.kind == KIND_MODEL)):
        rooms[entry.name][entry.room] = entry
    return [Candidate(item, details.get(item.name), rooms.get(item.name, {})) for item in artifacts]


def current_models(candidates: list[Candidate]) -> set[str]:
    """Nomes dos modelos treinados com as capturas e o código mais recentes de cada sala sua."""
    reference: dict[str, tuple[tuple[int, datetime], tuple[str, str | None]]] = {}
    for candidate in candidates:
        for room, entry in candidate.rooms.items():
            if entry.data_fingerprint is None:
                continue
            key = (entry.captures or 0, candidate.trained_at)
            if room not in reference or key > reference[room][0]:
                reference[room] = (key, (entry.data_fingerprint, candidate.code_version))
    return {
        candidate.name
        for candidate in candidates
        if candidate.rooms
        and all(
            entry.data_fingerprint is not None
            and (entry.data_fingerprint, candidate.code_version) == reference[room][1]
            for room, entry in candidate.rooms.items()
        )
    }


def _rank(candidate: Candidate, room: str | None) -> tuple:
    """Maior é melhor: abaixo do limite de falsos alarmes conta a deteção, acima, os alarmes."""
    recall, false_alarms = candidate.result(room)
    if recall is None or false_alarms is None:
        return 0, 0.0, 0.0, candidate.trained_at
    if false_alarms <= MAX_FALSE_ALARMS_PER_HOUR:
        return 2, recall, -false_alarms, candidate.trained_at
    return 1, -false_alarms, recall, candidate.trained_at


@dataclass(frozen=True)
class RoomMatch:
    """Uma sala de treino e quanto difere da sala descrita."""

    room: TrainingRoom
    difference: float

    @property
    def similar(self) -> bool:
        return self.difference <= SIMILAR_SIZE


@dataclass
class Recommendation:
    size: Size
    # Salas de treino, da mais parecida para a menos.
    rooms: list[RoomMatch]
    basis: str
    # Sala cujos resultados decidiram; None quando foram os de todas as salas.
    room: str | None
    # O primeiro é o recomendado.
    ranked: list[Candidate]
    current: set[str]


def recommend(session: Session, size: Size) -> Recommendation:
    """O modelo para uma sala com estas medidas, e as alternativas por ordem."""
    rooms = sorted(
        (
            RoomMatch(item, size_difference(size, Size(item.width_m, item.depth_m, item.area_m2)))
            for item in session.scalars(select(TrainingRoom))
        ),
        key=lambda match: (match.difference, match.room.room),
    )
    candidates = load_candidates(session)
    current = current_models(candidates)
    pool = [
        candidate
        for candidate in candidates
        if candidate.name in current
        and candidate.details is not None
        and candidate.details.split == "capture"
    ]
    if rooms and rooms[0].similar:
        room = rooms[0].room.room
        options = [item for item in pool if room in item.rooms and None not in item.result(room)]
        if options:
            options.sort(key=lambda item: _rank(item, room), reverse=True)
            return Recommendation(size, rooms, BASIS_SIMILAR_ROOM, room, options, current)
    most = max((len(item.rooms) for item in pool), default=0)
    options = [item for item in pool if len(item.rooms) == most and None not in item.result(None)]
    options.sort(key=lambda item: _rank(item, None), reverse=True)
    return Recommendation(
        size, rooms, BASIS_GENERAL if options else BASIS_NONE, None, options, current
    )
