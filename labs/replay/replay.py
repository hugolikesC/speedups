"""Content-addressed incremental evaluation for deterministic Python pipelines.

The public API is Node, Store, run and Session. All execution modes are explicit.
The only on-disk format is a local SQLite database of immutable results.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from graphlib import CycleError, TopologicalSorter
from hashlib import sha256
from heapq import heapify, heappop, heappush
import json
from pathlib import Path
import sqlite3
from typing import Any, Callable, Iterable, Mapping


class InvalidWorkflow(ValueError):
    """A graph or a proposed replacement is malformed."""


class ReplayMiss(LookupError):
    """A requested result has never been recorded."""

    def __init__(self, name: str, key: bytes):
        self.name = name
        self.key = key.hex()
        super().__init__(f"no recording for {name!r} ({self.key})")


class ReplayConflict(RuntimeError):
    """Executing the same key again produced different bytes."""


class CorruptRecord(RuntimeError):
    """An existing result or its binding failed an integrity check."""


@dataclass(frozen=True, slots=True)
class Node:
    """One pure operation. Each dependency binds a named input to a producer."""
    name: str
    op: str
    version: str
    params: dict | bytes
    deps: dict[str, str] = field(default_factory=dict)
    checkpoint: bool = False


@dataclass(frozen=True, slots=True)
class Result:
    outputs: dict[str, Any]
    keys: dict[str, str]
    digests: dict[str, str]
    executed: tuple[str, ...]
    hits: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ChangeSet:
    visited: tuple[str, ...]
    executed: tuple[str, ...]
    hits: tuple[str, ...]
    changed: tuple[str, ...]


Handlers = Mapping[str, Callable[[Any, dict[str, Any]], Any]]


_dumps = json.JSONEncoder(ensure_ascii=False, allow_nan=False,
                          sort_keys=True, separators=(",", ":")).encode
_loads = json.JSONDecoder().decode


def _check_json(value):
    # Python's JSON encoder silently converts tuples and non-string object keys.
    kind = type(value)
    if kind is dict:
        for key, child in value.items():
            if type(key) is not str:
                raise ValueError("object keys must be strings")
            _check_json(child)
    elif kind is list:
        for child in value:
            _check_json(child)
    elif kind not in (str, int, float, bool, type(None)):
        raise ValueError(f"unsupported data type {kind.__name__}")


def _encode(value) -> bytes:
    if type(value) is bytes:
        return b"B" + value
    if type(value) is int:
        return b"J" + str(value).encode()
    try:
        _check_json(value)
        return b"J" + _dumps(value).encode()
    except RecursionError as exc:
        raise ValueError("cyclic or excessively nested JSON value") from exc


def _decode(data: bytes):
    if data.startswith(b"B"):
        return data[1:]
    if data.startswith(b"J"):
        return _loads(data[1:].decode())
    raise CorruptRecord("invalid value tag")


def _text(s):
    if type(s) is not str or not s:
        raise InvalidWorkflow("expected a nonempty string")
    try:
        s.encode()
    except UnicodeEncodeError as exc:
        raise InvalidWorkflow("names must be valid UTF-8") from exc
    return s


def _hash(data: bytes) -> bytes:
    return sha256(data).digest()


@dataclass(frozen=True, slots=True)
class _Step:
    name: str
    op: str
    params: bytes
    deps: tuple[tuple[str, str], ...]
    prefix: bytes
    checkpoint: bool


def _freeze(node: Node) -> _Step:
    if not isinstance(node, Node):
        raise InvalidWorkflow("expected a Node")
    name, op, version = map(_text, (node.name, node.op, node.version))
    if type(node.params) not in (dict, bytes) or type(node.deps) is not dict:
        raise InvalidWorkflow("expected object or bytes params and an object of dependencies")
    if type(node.checkpoint) is not bool:
        raise InvalidWorkflow("checkpoint must be a boolean")
    deps = tuple(sorted((_text(k), _text(v)) for k, v in node.deps.items()))
    params = _encode(node.params)
    # A rename or a storage policy change cannot affect the handler's inputs.
    header = b"J" + _dumps([op, version, [alias for alias, _ in deps]]).encode()
    return _Step(name, op, params, deps, _hash(header) + _hash(params), node.checkpoint)


def _plan(nodes, targets=None):
    steps = {}
    graph = TopologicalSorter()
    for node in nodes:
        step = _freeze(node)
        if step.name in steps:
            raise InvalidWorkflow(f"duplicate node {step.name!r}")
        steps[step.name] = step
        graph.add(step.name, *(src for _, src in step.deps))
    try:
        order = tuple(graph.static_order())
    except CycleError as exc:
        raise InvalidWorkflow(f"dependency cycle {exc.args[1]!r}") from exc
    for name in order:
        if name not in steps:
            raise InvalidWorkflow(f"unknown dependency {name!r}")
    if targets is not None:
        if isinstance(targets, str):
            targets = [targets]
        required = {_text(name) for name in targets}
        missing = required.difference(steps)
        if missing:
            raise InvalidWorkflow(f"unknown target {min(missing)!r}")
        for name in reversed(order):
            if name in required:
                required.update(src for _, src in steps[name].deps)
        order = tuple(name for name in order if name in required)
    return {name: steps[name] for name in order}


_UNREAD = object()


@dataclass(slots=True)
class _Value:
    key: bytes
    digest: bytes
    data: bytes
    _scalar: Any = field(default=_UNREAD, compare=False, repr=False)

    def read(self):
        # Shared inputs with many consumers need only one scalar decode.
        # A container must be private to each consumer, even nested elements.
        if self._scalar is not _UNREAD:
            return self._scalar
        value = _decode(self.data)
        if type(value) not in (dict, list):
            self._scalar = value
        return value


def _seal(key, digest):
    return _hash(b"pipeline/binding/v1\0" + key + digest)


class Store:
    """An append-only local content store. Open one connection per thread."""

    def __init__(self, path: str | Path, *, readonly=False):
        self.readonly = readonly
        if readonly:
            path = Path(path).resolve().as_uri() + "?mode=ro"
        self._db = sqlite3.connect(path, uri=readonly, isolation_level=None)
        try:
            if not readonly:
                self._db.executescript("""
                    CREATE TABLE IF NOT EXISTS replay_values_v1 (
                        digest BLOB PRIMARY KEY, data BLOB NOT NULL
                    ) WITHOUT ROWID;
                    CREATE TABLE IF NOT EXISTS replay_records_v1 (
                        key BLOB PRIMARY KEY, digest BLOB NOT NULL, seal BLOB NOT NULL
                    ) WITHOUT ROWID;
                """)
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        self._db.close()

    def stats(self) -> dict[str, int]:
        """Count persisted keys, distinct values and tagged payload bytes."""
        n, objects, size = self._db.execute("""
            SELECT (SELECT count(*) FROM replay_records_v1),
                   count(*), coalesce(sum(length(data)), 0) FROM replay_values_v1
        """).fetchone()
        return {"records": n, "objects": objects, "payload_bytes": size}

    def _get(self, key) -> _Value | None:
        row = self._db.execute("""
            SELECT r.digest, r.seal, v.data FROM replay_records_v1 r
            LEFT JOIN replay_values_v1 v ON v.digest = r.digest WHERE r.key = ?
        """, (key,)).fetchone()
        if row is None:
            return None
        digest, seal, data = row
        if (type(digest) is not bytes or type(data) is not bytes
                or _seal(key, digest) != seal or _hash(data) != digest):
            raise CorruptRecord(f"bad recording {key.hex()}")
        return _Value(key, digest, data)

    def _commit(self, pending):
        if not pending:
            return
        # Handlers run outside the write lock. Concurrent insertions must agree.
        db = self._db
        db.execute("BEGIN IMMEDIATE")
        try:
            for value in pending.values():
                key, digest, data = value.key, value.digest, value.data
                cur = db.execute("INSERT OR IGNORE INTO replay_records_v1 VALUES (?, ?, ?)",
                                 (key, digest, _seal(key, digest)))
                if not cur.rowcount:
                    if self._get(key) != value:
                        raise ReplayConflict(f"different results for {key.hex()}")
                    continue
                cur = db.execute("INSERT OR IGNORE INTO replay_values_v1 VALUES (?, ?)",
                                 (digest, data))
                if not cur.rowcount:
                    old = db.execute("SELECT data FROM replay_values_v1 WHERE digest = ?",
                                     (digest,)).fetchone()
                    if old != (data,):
                        raise CorruptRecord(f"invalid payload for {digest.hex()}")
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise


class _Batch:
    def __init__(self, handlers, db, mode, namespace, cache):
        if mode not in ("fresh", "record", "replay", "update"):
            raise ValueError("expected fresh, record, replay or update")
        if cache not in ("all", "checkpoints") or (mode == "replay" and cache != "all"):
            raise ValueError("expected all or checkpoints, strict replay requires all")
        if mode != "fresh" and not isinstance(db, Store):
            raise ValueError("a Store is required for this mode")
        if mode in ("record", "update") and db.readonly:
            raise ValueError("record and update require a writable Store")
        self.scope = _hash(b"pipeline/key/v1\0" + _text(namespace).encode())
        self.handlers = handlers
        self.db = db
        self.mode = mode
        self.cache = cache
        self.pending = {}
        self.executed = []
        self.hits = []

    def evaluate(self, step, resolve):
        parents = [(alias, resolve(src)) for alias, src in step.deps]
        key = _hash(self.scope + step.prefix + b"".join(v.digest for _, v in parents))
        cacheable = self.mode != "fresh" and (self.cache == "all" or step.checkpoint)
        if cacheable and self.mode in ("update", "replay"):
            value = self.pending.get(key) or self.db._get(key)
            if value is not None:
                self.hits.append(step.name)
                return value
            if self.mode == "replay":
                raise ReplayMiss(step.name, key)
        if step.op not in self.handlers:
            raise InvalidWorkflow(f"missing handler for {step.op!r}")
        # Materialize private copies so one consumer cannot mutate another's input.
        inputs = {alias: v.read() for alias, v in parents}
        output = self.handlers[step.op](_decode(step.params), inputs)
        data = _encode(output)
        scalar = _UNREAD if type(output) in (dict, list) else output
        value = _Value(key, _hash(data), data, scalar)
        self.executed.append(step.name)
        if cacheable and self.pending.setdefault(key, value) != value:
            raise ReplayConflict(f"different results for {key.hex()}")
        return value

    def commit(self):
        if self.pending:
            self.db._commit(self.pending)


def run(nodes: Iterable[Node], handlers: Handlers, db: Store | None = None, *,
        mode: str, targets: Iterable[str] | str | None = None,
        namespace: str = "default", cache: str = "all") -> Result:
    """Evaluate a graph from its description. A strict replay never calls a handler.

    fresh bypasses the store. record forces execution and checks consistency.
    update reuses recordings and computes misses. replay requires a complete match.
    """
    steps = _plan(nodes, targets)
    batch = _Batch(handlers, db, mode, namespace, cache)
    state = {}
    for name, step in steps.items():
        state[name] = batch.evaluate(step, state.__getitem__)
    result = Result({k: v.read() for k, v in state.items()},
                    {k: v.key.hex() for k, v in state.items()},
                    {k: v.digest.hex() for k, v in state.items()},
                    tuple(batch.executed), tuple(batch.hits))
    batch.commit()
    return result


class Session:
    """Maintain one fixed graph. Edits specify the new definitions of changed nodes.

    Give all changes together. Visit an edited node or an immediate consumer of
    a changed value once, in topological order. On failure preserve the old state.
    """

    def __init__(self, nodes: Iterable[Node], handlers: Handlers, db: Store, *,
                 namespace: str = "default"):
        self._steps = _plan(nodes)
        self._order = tuple(self._steps)
        self._rank = {name: i for i, name in enumerate(self._order)}
        self._children = defaultdict(set)
        for name, step in self._steps.items():
            for _, parent in step.deps:
                self._children[parent].add(self._rank[name])
        self._handlers = handlers
        self._db = db
        self._namespace = _text(namespace)
        self._state = {}
        self._busy = False

    def output(self, name: str):
        """Read a private copy of one value from the last successful evaluation."""
        return self._state[name].read()

    def outputs(self) -> dict[str, Any]:
        # Inspecting a full snapshot leaves lazy scalar caches untouched.
        return {name: _decode(v.data) for name, v in self._state.items()}

    def apply(self, replacements: Iterable[Node] = (), *, mode: str) -> ChangeSet:
        if mode not in ("update", "replay"):
            raise ValueError("a session requires update or replay")
        if self._busy:
            raise RuntimeError("session edits cannot be nested")
        self._busy = True
        try:
            return self._apply(replacements, mode)
        finally:
            self._busy = False

    def _apply(self, replacements, mode):
        batch = _Batch(self._handlers, self._db, mode, self._namespace, "all")
        edits = {}
        for node in replacements:
            step = _freeze(node)
            old = self._steps.get(step.name)
            if old is None or old.deps != step.deps:
                raise InvalidWorkflow("topology changed, build a new session")
            if step.name in edits:
                raise InvalidWorkflow(f"duplicate edit {step.name!r}")
            edits[step.name] = step

        overlay = {}
        changed = []

        def resolve(name):
            return overlay.get(name) or self._state[name]

        def candidates():
            if not self._state:
                yield from self._order
                return
            queue = [self._rank[k] for k, step in edits.items()
                     if step.prefix != self._steps[k].prefix]
            heapify(queue)
            scheduled = set(queue)
            while queue:
                name = self._order[heappop(queue)]
                yield name
                if self._state[name].digest != overlay[name].digest:
                    for child in self._children.get(name, ()):
                        if child not in scheduled:
                            scheduled.add(child)
                            heappush(queue, child)

        for name in candidates():
            step = edits.get(name) or self._steps[name]
            value = batch.evaluate(step, resolve)
            overlay[name] = value
            old = self._state.get(name)
            if old is None or old.digest != value.digest:
                changed.append(name)

        # No current definitions or results change until the complete batch commits.
        batch.commit()
        self._steps.update(edits)
        self._state.update(overlay)
        return ChangeSet(tuple(overlay), tuple(batch.executed), tuple(batch.hits),
                         tuple(changed))
