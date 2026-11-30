"""Built-in messaging: humans and agents are both participants in the same rooms."""

from meli.messaging.matrix import MatrixClient, MatrixError, MatrixTransport
from meli.messaging.models import Message, Participant, ParticipantKind, Room
from meli.messaging.transport import InMemoryTransport, Transport

__all__ = [
    "InMemoryTransport",
    "MatrixClient",
    "MatrixError",
    "MatrixTransport",
    "Message",
    "Participant",
    "ParticipantKind",
    "Room",
    "Transport",
]
