"""Cross-process session persistence.

Provides a pluggable `SessionStore` abstraction with a zero-dependency
JSON-file implementation so that agent conversations survive process
restarts.

Design goals
------------
- **Decouple state from runtime**: only serialize data (messages + meta),
  never tools / llm_client / logger / cancel_event.
- **Atomic writes**: write to a temp file then `os.replace()` to avoid
  corruption on crash / power loss.
- **Concurrency safety**: per-session advisory file lock (`fcntl.flock`
  on POSIX, `msvcrt.locking` on Windows) so multiple processes writing
  the same session won't interleave and corrupt the file.
- **Schema evolution**: `schema_version` field + `_migrate()` hook.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
from abc import ABC, abstractmethod
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from pydantic import BaseModel, Field

from .schema import Message

logger = logging.getLogger(__name__)

# Current on-disk format version. Bump when SessionState fields change in a
# backward-incompatible way, and add a branch in `_migrate()`.
CURRENT_SCHEMA_VERSION = 1


# --------------------------------------------------------------------------- #
# Session state model
# --------------------------------------------------------------------------- #
class SessionState(BaseModel):
    """Serializable snapshot of an agent conversation."""

    session_id: str
    messages: list[Message]
    system_prompt: str

    # Token-accounting state (affects summarization trigger in Agent)
    api_total_tokens: int = 0
    skip_next_token_check: bool = False

    # Metadata for consistency checks on resume
    model: str = ""
    provider: str = ""
    workspace_dir: str = ""

    schema_version: int = CURRENT_SCHEMA_VERSION
    updated_at: float = Field(default_factory=time.time)


def _migrate(raw: dict[str, Any]) -> dict[str, Any]:
    """Upgrade an on-disk payload to the current schema version.

    Add a new branch whenever CURRENT_SCHEMA_VERSION is bumped. Keeps old
    session files loadable after field changes.
    """
    version = raw.get("schema_version", 0)
    # Example future migration:
    # if version < 2:
    #     raw["new_field"] = default_value
    #     version = 2
    raw["schema_version"] = CURRENT_SCHEMA_VERSION
    return raw


# --------------------------------------------------------------------------- #
# Abstract store
# --------------------------------------------------------------------------- #
class SessionStore(ABC):
    """Abstract backend for session persistence."""

    @abstractmethod
    async def load(self, session_id: str) -> SessionState | None:
        """Return the stored state, or None if the session doesn't exist."""

    @abstractmethod
    async def save(self, state: SessionState) -> None:
        """Atomically persist the given state."""

    @abstractmethod
    async def delete(self, session_id: str) -> None:
        """Remove a session; no-op if it doesn't exist."""

    @abstractmethod
    async def list_sessions(self) -> list[str]:
        """Return all known session ids (order unspecified)."""


# --------------------------------------------------------------------------- #
# Cross-platform advisory file lock
# --------------------------------------------------------------------------- #
@contextmanager
def _file_lock(lock_path: Path) -> Iterator[None]:
    """Cross-process advisory lock tied to a lock file.

    Ensures no two processes concurrently write the same session file.
    Falls back silently if the platform lacks proper lock primitives.
    """
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    # Open in append mode so merely acquiring the lock doesn't truncate.
    f = open(lock_path, "a+")
    try:
        if sys.platform == "win32":
            import msvcrt

            while True:
                try:
                    msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
                    break
                except OSError:
                    time.sleep(0.05)
            try:
                yield
            finally:
                try:
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
        else:
            import fcntl

            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    finally:
        f.close()


# --------------------------------------------------------------------------- #
# JSON-file backend
# --------------------------------------------------------------------------- #
class JsonFileSessionStore(SessionStore):
    """Store sessions as one JSON file per session under ``root``.

    Layout::

        root/
          {session_id}.json      <- state
          {session_id}.json.lock <- advisory lock (empty marker)

    Atomicity: ``save()`` writes to ``{session_id}.json.tmp`` then
    ``os.replace()``-s onto the final path. ``os.replace`` is atomic on
    POSIX and on Windows (Python 3.3+), so readers never observe a
    half-written file.
    """

    def __init__(self, root: str | Path = ".mini_agent/sessions"):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    # -- path helpers --------------------------------------------------- #
    def _path(self, session_id: str) -> Path:
        if not session_id or "/" in session_id or "\\" in session_id:
            raise ValueError(f"Invalid session_id: {session_id!r}")
        return self.root / f"{session_id}.json"

    def _lock_path(self, session_id: str) -> Path:
        return self.root / f"{session_id}.json.lock"

    # -- API ------------------------------------------------------------ #
    async def load(self, session_id: str) -> SessionState | None:
        path = self._path(session_id)
        if not path.exists():
            return None
        with _file_lock(self._lock_path(session_id)):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as e:
                logger.error(f"Failed to read session {session_id}: {e}")
                return None
        raw = _migrate(raw)
        try:
            return SessionState.model_validate(raw)
        except Exception as e:
            logger.error(f"Session {session_id} failed schema validation: {e}")
            return None

    async def save(self, state: SessionState) -> None:
        path = self._path(state.session_id)
        tmp = path.with_suffix(path.suffix + ".tmp")
        state.updated_at = time.time()
        state.schema_version = CURRENT_SCHEMA_VERSION
        payload = state.model_dump_json(indent=2)

        with _file_lock(self._lock_path(state.session_id)):
            # Write to tmp then atomically replace the final file.
            tmp.write_text(payload, encoding="utf-8")
            # Best-effort fsync so the bytes hit disk before rename on
            # systems where that matters (Linux ext4 with certain mount
            # options). Ignore if unsupported.
            try:
                with open(tmp, "rb") as fh:
                    os.fsync(fh.fileno())
            except OSError:
                pass
            os.replace(tmp, path)

    async def delete(self, session_id: str) -> None:
        path = self._path(session_id)
        with _file_lock(self._lock_path(session_id)):
            try:
                path.unlink(missing_ok=True)
            except OSError as e:
                logger.warning(f"Failed to delete session {session_id}: {e}")

    async def list_sessions(self) -> list[str]:
        if not self.root.exists():
            return []
        return sorted(
            p.stem
            for p in self.root.iterdir()
            if p.is_file() and p.suffix == ".json"
        )