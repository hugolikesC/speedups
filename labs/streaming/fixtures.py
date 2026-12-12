"""Deterministic log and metric feeds for local streaming experiments.

All measurements, channels and messages are synthetic. One SSE event
contains one JSON object. Sequence numbers start at zero.
"""
from __future__ import annotations

import json
from itertools import islice
from random import Random
from typing import Iterable, Iterator

Record = dict[str, str | int]
Packet = tuple[int, bytes]

_TEXT = (
    "sample started", "café", "batch ready", "東京", 'field "a"', "Δt",
    "row 1\nrow 2", "🍀", "path\\part", "e\u0301", "rate 100%", "مرحبا",
)
_SENSORS = ("east", "west", "Zürich", "東京")


def _indices(count: int) -> range:
    if count < 0:
        raise ValueError("count must be nonnegative")
    return range(count)


def text_parts(count: int = 128) -> tuple[str, ...]:
    """Exact log text payloads, including escaped controls and Unicode."""
    return tuple(_TEXT[i % len(_TEXT)] for i in _indices(count))


def log_records(count: int = 128) -> Iterator[Record]:
    for i in _indices(count):
        yield {"kind": "log", "seq": i, "text": _TEXT[i % len(_TEXT)]}


def metric_records(count: int = 128) -> Iterator[Record]:
    """Integer sample durations, in the same unit on all channels."""
    for i in _indices(count):
        yield {"kind": "metric", "seq": i, "sensor": _SENSORS[i % len(_SENSORS)],
               "unit": "ms", "value": 5 + (37*i + 11) % 96}


def mixed_records(count: int = 128) -> Iterator[Record]:
    for i, (measurement, log) in enumerate(zip(metric_records(count), log_records(count))):
        yield log if i % 3 == 0 else measurement


def frames(records: Iterable[Record], *, eol: bytes = b"\n",
           named: bool = True) -> Iterator[bytes]:
    """One complete event per frame, with no id or retry field."""
    if eol not in (b"\n", b"\r", b"\r\n"):
        raise ValueError("eol must be LF, CR or CRLF")
    for record in records:
        kind = record["kind"]
        if kind not in ("log", "metric"):
            raise ValueError("expected a log or metric record")
        prefix = b"event: " + kind.encode("ascii") + eol if named else b""
        data = json.dumps(record, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf-8")
        yield prefix + b"data: " + data + eol + eol


def text_stream(count: int = 128, *, eol: bytes = b"\n", named: bool = True) -> bytes:
    return b"".join(frames(log_records(count), eol=eol, named=named))


def metrics_stream(count: int = 128, *, eol: bytes = b"\n", named: bool = True) -> bytes:
    return b"".join(frames(metric_records(count), eol=eol, named=named))


def mixed_stream(count: int = 128, *, eol: bytes = b"\n", named: bool = True) -> bytes:
    return b"".join(frames(mixed_records(count), eol=eol, named=named))


def chunks(data: bytes, size: int = 4096) -> Iterator[bytes]:
    """Byte boundaries can fall inside multibyte characters or CRLF."""
    if size < 1:
        raise ValueError("size must be positive")
    for i in range(0, len(data), size):
        yield data[i:i+size]


def random_chunks(data: bytes, seed: int = 0, maximum: int = 4096) -> Iterator[bytes]:
    if maximum < 1:
        raise ValueError("maximum must be positive")
    rng = Random(seed)
    i = 0
    while i < len(data):
        end = i + rng.randint(1, maximum)
        yield data[i:end]
        i = end


def scheduled_chunks(events: Iterable[bytes], *, interval_ns: int = 1_000_000,
                     batch_size: int = 4, chunk_size: int = 256) -> Iterator[Packet]:
    """Yield (release time in ns, bytes) without sleeping.

    Event i is produced at i * interval_ns. A batch is released when its
    last event is produced. The final, possibly partial batch follows the
    same rule. All fragments of one batch share that release time.
    """
    if interval_ns < 0 or batch_size < 1 or chunk_size < 1:
        raise ValueError("invalid schedule")
    source = iter(events)
    produced = 0
    while batch := tuple(islice(source, batch_size)):
        produced += len(batch)
        release = (produced-1)*interval_ns
        for part in chunks(b"".join(batch), chunk_size):
            yield release, part
