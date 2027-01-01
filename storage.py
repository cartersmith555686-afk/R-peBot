from __future__ import annotations

import asyncio
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    """Flat JSON permission store. In-memory reads, atomic writes."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()
        self._data: dict[str, Any] = {"version": 1, "perms": {}}
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text("utf-8"))
                if isinstance(loaded, dict):
                    self._data.update(loaded)
            except (json.JSONDecodeError, OSError):
                pass
        self._data.setdefault("perms", {})

    # -- reads ---------------------------------------------------------
    def has(self, user_id: int, command: str) -> bool:
        return command in self._data["perms"].get(str(user_id), {})

    def commands_for(self, user_id: int) -> list[str]:
        return sorted(self._data["perms"].get(str(user_id), {}))

    def users_for(self, command: str) -> list[int]:
        return [
            int(uid)
            for uid, cmds in self._data["perms"].items()
            if command in cmds
        ]

    def users(self) -> dict[str, dict[str, Any]]:
        return self._data["perms"]

    def count(self, command: str) -> int:
        return len(self.users_for(command))

    # -- writes --------------------------------------------------------
    async def grant(self, user_id: int, command: str, by: int) -> None:
        async with self._lock:
            self._data["perms"].setdefault(str(user_id), {})[command] = {
                "by": str(by),
                "at": _now(),
            }
            await self._flush()

    async def revoke(self, user_id: int, command: str) -> bool:
        async with self._lock:
            entry = self._data["perms"].get(str(user_id))
            if not entry or command not in entry:
                return False
            del entry[command]
            if not entry:
                del self._data["perms"][str(user_id)]
            await self._flush()
            return True

    async def revoke_all(self, command: str) -> int:
        async with self._lock:
            removed = 0
            for uid in list(self._data["perms"]):
                if command in self._data["perms"][uid]:
                    del self._data["perms"][uid][command]
                    removed += 1
                    if not self._data["perms"][uid]:
                        del self._data["perms"][uid]
            await self._flush()
            return removed

    async def wipe_user(self, user_id: int) -> bool:
        async with self._lock:
            if str(user_id) not in self._data["perms"]:
                return False
            del self._data["perms"][str(user_id)]
            await self._flush()
            return True

    async def _flush(self) -> None:
        payload = json.dumps(self._data, indent=2, ensure_ascii=False)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
            os.replace(tmp, self.path)
        except OSError:
            Path(tmp).unlink(missing_ok=True)
