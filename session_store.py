"""Bounded, ephemeral workspaces for the single-process research server."""
from dataclasses import dataclass, field
from time import monotonic
from secrets import token_urlsafe
import asyncio

@dataclass
class Workspace:
    rows: list = field(default_factory=list)
    audio: dict = field(default_factory=dict)
    models: dict = field(default_factory=dict)
    sessions: list = field(default_factory=list)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    seen: float = field(default_factory=monotonic)
    active: int = 0

class Workspaces:
    def __init__(self, limit=32, ttl=1800, clock=monotonic):
        self.items = {}
        self.limit, self.ttl, self.clock = limit, ttl, clock

    def acquire(self, key):
        now = self.clock()
        for old, state in list(self.items.items()):
            if not state.active and now - state.seen >= self.ttl:
                del self.items[old]
        if key not in self.items:
            if len(self.items) >= self.limit:
                raise OverflowError("Workspace capacity reached. Try again later.")
            key = token_urlsafe(32)
            self.items[key] = Workspace()
        state = self.items[key]
        state.active += 1
        state.seen = now
        return key, state

    def release(self, state):
        state.active -= 1
        state.seen = self.clock()
