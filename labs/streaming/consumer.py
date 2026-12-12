"""Bounded, single-pass JSON events from SSE frames or individual NDJSON lines.

A named SSE event supplies the kind when absent. An empty or "message" event
allows any JSON kind. Other conflicts raise FeedError before updating state.
Metrics require a sensor and a finite value, with optional unit. Logs require
text. Other kinds pass through and contribute to the channel counts.
"""

from __future__ import annotations

import json
import math
from collections import deque
from typing import NamedTuple, Protocol


class FeedError(ValueError):
    """Invalid record or exhausted limit. The caller can skip the bad record."""


class Event(Protocol):
    @property
    def event(self) -> str: ...

    @property
    def data(self) -> str: ...


class Update(NamedTuple):
    kind: str
    seq: int | None
    channel: str
    data: dict


class Metric(NamedTuple):
    count: int
    total: int | float
    minimum: int | float
    maximum: int | float

    @property
    def mean(self) -> float:
        return self.total / self.count


class Summary(NamedTuple):
    count: int
    log_count: int
    channels: dict[str, int]
    metrics: dict[tuple[str, str], Metric]
    logs: tuple[Update, ...]

    @property
    def dropped_logs(self) -> int:
        return self.log_count - len(self.logs)


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise FeedError("duplicate JSON member")
    return obj


def _finite(token):
    value = float(token)
    if not math.isfinite(value):
        raise FeedError("nonfinite JSON number")
    return value


_DECODER = json.JSONDecoder(object_pairs_hook=_object, parse_constant=_finite, parse_float=_finite)


def _copy_log(obj: dict) -> dict:
    """Copy the mutable parts of a decoded JSON tree without recursion."""
    root = obj.copy()
    pending = [root]
    while pending:
        node = pending.pop()
        children = node.items() if type(node) is dict else enumerate(node)
        for key, child in children:
            # JSON has only two container types. Scalars can safely be shared.
            if type(child) is dict or type(child) is list:
                clone = child.copy()
                node[key] = clone
                pending.append(clone)
    return root


def _label(value, field, allow_empty=False):
    if not isinstance(value, str) or len(value) > 256 or (not allow_empty and not value):
        raise FeedError(f"invalid {field} label")
    return value


class _Running:
    """Exact sums of the parsed values, rounded once for floating output.

    The common integer-only case has a single accumulator. For mixed or
    floating samples all denominators are powers of two, so switching to
    the largest one seen so far is exact even across cancellation.
    """

    __slots__ = ("count", "total", "scale", "minimum", "maximum")

    def __init__(self):
        self.count = self.total = self.scale = 0
        self.minimum, self.maximum = math.inf, -math.inf

    def add(self, x):
        if type(x) not in (int, float):
            raise FeedError("metric value must be numeric")
        if type(x) is int and not self.scale:
            total, scale = self.total + x, 0
        else:
            p, d = x.as_integer_ratio()
            prev = self.scale or 1
            if d > prev:
                total, scale = self.total * (d // prev) + p, d
            else:
                total, scale = self.total + p * (prev // d), prev
        try:
            if not math.isfinite(total / scale if scale else total):
                raise FeedError("metric total overflow")
        except OverflowError as exc:
            raise FeedError("metric value out of range") from exc
        self.total, self.scale = total, scale
        self.minimum = min(self.minimum, x)
        self.maximum = max(self.maximum, x)
        self.count += 1

    def snapshot(self):
        total = self.total / self.scale if self.scale else self.total
        return Metric(self.count, total, self.minimum, self.maximum)


class FeedConsumer:
    """Aggregate one event at a time and return its decoded Update immediately.

    A channel defaults to the metric sensor or, for other events, the kind.
    Metrics are grouped by (sensor, unit). Labels are at most 256 characters.
    Sequence numbers are optional nonnegative integers, with no reordering.

    Retain the newest log suffix within both max_logs and max_log_chars
    (raw JSON characters). Zero disables retention. A log over the retention
    budget still counts and clears the suffix. The record and cardinality
    limits instead reject an event atomically. finish() is a detached snapshot.
    """

    def __init__(self, *, max_logs=128, max_log_chars=65536, max_channels=1024,
                 max_metrics=1024, max_record_chars=1 << 20):
        limits = max_logs, max_log_chars, max_channels, max_metrics, max_record_chars
        if any(type(n) is not int or n < 0 for n in limits):
            raise ValueError("limits must be nonnegative integers")
        self._max_logs, self._log_budget = max_logs, max_log_chars
        self._max_channels, self._max_metrics = max_channels, max_metrics
        self._record_limit = max_record_chars
        self._channels: dict[str, int] = {}
        self._metrics: dict[tuple[str, str], _Running] = {}
        self._logs: deque[tuple[str, int | None, dict, int]] = deque()
        self._count = self._log_count = self._log_chars = 0

    def accept(self, event: Event) -> Update:
        """Consume an already framed SSE event."""
        return self.accept_json(event.data, event.event)

    def accept_json(self, data: str, event: str = "") -> Update:
        """Consume one complete JSON object, including an optional line ending."""
        if not isinstance(data, str) or len(data) > self._record_limit:
            raise FeedError("expected a JSON string within max_record_chars")
        _label(event, "event", allow_empty=True)
        try:
            obj = _DECODER.decode(data)
        except FeedError:
            raise
        except (ValueError, RecursionError, OverflowError) as exc:
            raise FeedError("invalid JSON record") from exc
        if not isinstance(obj, dict):
            raise FeedError("expected a JSON object")
        kind = _label(obj.get("kind", event or "message"), "kind")
        if event not in ("", "message", kind):
            raise FeedError("SSE event disagrees with JSON kind")
        seq = obj.get("seq")
        if "seq" in obj and (type(seq) is not int or seq < 0):
            raise FeedError("invalid sequence number")
        sensor = _label(obj.get("sensor"), "sensor") if kind == "metric" else None
        channel = _label(obj.get("channel", sensor or kind), "channel")
        if channel not in self._channels and len(self._channels) >= self._max_channels:
            raise FeedError("channel limit reached")

        if kind == "metric":
            key = sensor, _label(obj.get("unit", ""), "unit", allow_empty=True)
            metric = self._metrics.get(key)
            if metric is None:
                if len(self._metrics) >= self._max_metrics:
                    raise FeedError("metric limit reached")
                metric = _Running()
            metric.add(obj.get("value"))
            self._metrics[key] = metric
        elif kind == "log":
            if not isinstance(obj.get("text"), str):
                raise FeedError("log text must be a string")
            if self._max_logs and self._log_budget:
                size = len(data)
                if size > self._log_budget:
                    self._logs.clear()
                    self._log_chars = 0
                else:
                    # Preserve wire character accounting, even for escaped strings.
                    self._logs.append((channel, seq, _copy_log(obj), size))
                    self._log_chars += size
                    while len(self._logs) > self._max_logs or self._log_chars > self._log_budget:
                        self._log_chars -= self._logs.popleft()[3]
            self._log_count += 1

        self._channels[channel] = self._channels.get(channel, 0) + 1
        self._count += 1
        return Update(kind, seq, channel, obj)

    def finish(self) -> Summary:
        """Copy bounded state. Subsequent accepts do not change this summary."""
        metrics = {key: value.snapshot() for key, value in self._metrics.items()}
        logs = tuple(Update("log", seq, ch, _copy_log(obj)) for ch, seq, obj, _ in self._logs)
        return Summary(self._count, self._log_count, self._channels.copy(), metrics, logs)
