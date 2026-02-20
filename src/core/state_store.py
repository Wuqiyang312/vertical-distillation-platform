from __future__ import annotations


class StateStore:
    def __init__(self) -> None:
        self._state: dict[str, str] = {}

    def set(self, key: str, value: str) -> None:
        self._state[key] = value

    def get(self, key: str, default: str | None = None) -> str | None:
        return self._state.get(key, default)
