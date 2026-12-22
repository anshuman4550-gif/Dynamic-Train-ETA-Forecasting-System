"""In-memory store for latest train operational states."""

from __future__ import annotations

import threading
from typing import Any


class TrainStateStore:
    """Thread-safe store of latest train states (updated via WebSocket/simulator)."""

    def __init__(self) -> None:
        self._states: dict[int, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def set_state(self, train_id: int, state: dict[str, Any]) -> None:
        with self._lock:
            self._states[train_id] = state

    def get_state(self, train_id: int) -> dict[str, Any] | None:
        with self._lock:
            return self._states.get(train_id)

    def clear(self, train_id: int | None = None) -> None:
        with self._lock:
            if train_id is None:
                self._states.clear()
            else:
                self._states.pop(train_id, None)


train_state_store = TrainStateStore()
