"""Persistent exact byte responses for deterministic document processing.

The caller supplies a namespace that covers every input other than the
payload, including the processor version and relevant settings. Use a new
namespace if any of those inputs change. Reusing a key for a different
response aborts the entire write.

Handles may be shared by threads. Open a separate handle in each process.
Reads see one snapshot across all batches. Concurrent writes serialize
through SQLite, with a 30 second lock timeout. Database errors propagate.
"""

from __future__ import annotations

import hashlib
import sqlite3
import threading
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from os import PathLike


class CacheConflict(ValueError):
    """An existing key already has a different response."""


_BATCH = 512
_TABLE = """
    CREATE TABLE IF NOT EXISTS document_responses_sha256_16_v1 (
        namespace BLOB NOT NULL,
        digest BLOB NOT NULL,
        payload BLOB NOT NULL,
        response BLOB NOT NULL,
        PRIMARY KEY (namespace, digest, payload)
    ) WITHOUT ROWID
"""
_INSERT = """
    INSERT OR IGNORE INTO document_responses_sha256_16_v1
    (namespace, digest, payload, response) VALUES (?, ?, ?, ?)
"""
_MATCH = """
    SELECT response = ? FROM document_responses_sha256_16_v1
    WHERE namespace = ? AND digest = ? AND payload = ?
"""


def _digest(payload: bytes) -> bytes:
    # A short index prefix speeds comparisons of long, nearly equal blocks.
    return hashlib.sha256(payload).digest()[:16]


def _checked(value: bytes) -> bytes:
    if type(value) is not bytes:
        raise TypeError("namespace, payloads and responses must be bytes")
    return value


class SQLiteCache:
    """Immutable mapping from (namespace, payload) to response bytes."""

    def __init__(self, path: str | PathLike[str]) -> None:
        self._lock = threading.Lock()
        # Use explicit SQL transaction boundaries on all supported Pythons.
        options = {"autocommit": True} if hasattr(sqlite3, "LEGACY_TRANSACTION_CONTROL") else {}
        db = sqlite3.connect(
            path, timeout=30.0, isolation_level=None, check_same_thread=False, **options
        )
        try:
            db.execute(_TABLE)
        except BaseException:
            db.close()
            raise
        self._db: sqlite3.Connection | None = db

    def _open(self) -> sqlite3.Connection:
        if self._db is None:
            raise ValueError("cache is closed")
        return self._db

    def __enter__(self) -> SQLiteCache:
        with self._lock:
            self._open()
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()

    def close(self) -> None:
        with self._lock:
            if self._db is not None:
                self._db.close()
                self._db = None

    @contextmanager
    def _transaction(self, *, write: bool) -> Iterator[sqlite3.Connection]:
        with self._lock:
            db = self._open()
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            try:
                yield db
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def get_many(self, namespace: bytes, payloads: Iterable[bytes]) -> dict[bytes, bytes]:
        """Return the hits in a single snapshot. Empty responses are hits."""
        _checked(namespace)
        wanted = {_checked(payload) for payload in payloads}
        digests = list({_digest(payload) for payload in wanted})
        hits = {}
        with self._transaction(write=False) as db:
            for start in range(0, len(digests), _BATCH):
                group = digests[start : start + _BATCH]
                marks = ",".join("?" for _ in group)
                query = (
                    "SELECT payload, response FROM document_responses_sha256_16_v1 "
                    f"WHERE namespace = ? AND digest IN ({marks})"
                )
                for payload, response in db.execute(query, (namespace, *group)):
                    # Digest collisions can add candidates. Only full, byte-exact
                    # payloads requested in this namespace can enter the result.
                    if payload in wanted:
                        hits[payload] = response
        return hits

    def put_many(self, namespace: bytes, entries: dict[bytes, bytes]) -> None:
        """Atomically add entries, accepting identical repeats only."""
        _checked(namespace)
        rows = [
            (namespace, _digest(_checked(key)), key, _checked(value))
            for key, value in entries.items()
        ]
        with self._transaction(write=True) as db:
            for ns, digest, payload, response in rows:
                if db.execute(_INSERT, (ns, digest, payload, response)).rowcount:
                    continue
                same = db.execute(_MATCH, (response, ns, digest, payload)).fetchone()
                if same != (1,):
                    raise CacheConflict("different response for an existing document block")
