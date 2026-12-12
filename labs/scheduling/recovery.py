"""Reassemble finite, unordered job batches from local workers.

    from recovery import recover

    def worker(ids, attempt):
        return [(i, {"square": i*i}) for i in reversed(ids) if i or attempt > 1]

    result = recover([0, 1, 2], worker, max_attempts=2)
    assert list(result.values) == [0, 1, 2] and result.submissions == 4

The only source of responses is the supplied callback. No I/O or timers.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from math import isfinite
from typing import TypeAlias, Union

ID: TypeAlias = str | int
JSON: TypeAlias = Union[None, bool, int, float, str, list["JSON"], dict[str, "JSON"]]
Dispatch: TypeAlias = Callable[[tuple[ID, ...], int], Iterable[tuple[ID, JSON]]]


class RetryableError(RuntimeError):
    """A worker batch was interrupted. Retain every valid response yielded so far."""


@dataclass(frozen=True)
class RecoveryResult:
    """Successful payload copies and pending IDs, both in original submission order.

    attempts counts callback invocations. submissions counts individual IDs sent,
    including retries. duplicates counts repeated, matching replies.
    """
    values: dict[ID, JSON]
    missing: tuple[ID, ...]
    attempts: int
    submissions: int
    duplicates: int = 0


def _id(key: ID) -> None:
    if type(key) is not int and (type(key) is not str or not key):
        raise ValueError("ID must be a nonempty string or an integer")


def _copy(value: JSON) -> JSON:
    # Take ownership before the producer resumes and possibly reuses its buffer.
    if value is None or type(value) in (bool, int, str):
        return value
    if type(value) is float and isfinite(value):
        return value
    if type(value) is list:
        return [_copy(v) for v in value]
    if type(value) is dict and all(type(k) is str for k in value):
        return {k: _copy(v) for k, v in value.items()}
    raise ValueError("expected a finite JSON value with string object keys")


def _same(a: JSON, b: JSON) -> bool:
    if type(a) is not type(b):
        return False
    # The snapshot a is finite. Recurse once per level, without an extra
    # generator frame that could reject a depth already accepted by _copy.
    if type(a) is dict:
        if len(a) != len(b):
            return False
        for key, value in b.items():
            if type(key) is not str or key not in a or not _same(a[key], value):
                return False
        return True
    if type(a) is list:
        if len(a) != len(b):
            return False
        for x, y in zip(a, b):
            if not _same(x, y):
                return False
        return True
    if type(a) is float:
        return a.hex() == b.hex()
    return a == b


def recover(ids: Iterable[ID], dispatch: Dispatch, *, max_attempts: int = 3,
            max_records_per_attempt: int | None = None) -> RecoveryResult:
    """Call dispatch(pending_ids, attempt) until complete or the budget expires.

    IDs are unique nonempty strings or integers, excluding booleans. Attempts
    start at 1. Each finite call yields (id, value) pairs for any original ID
    in any order. For a mapping, return its items(). Omit a response to retry
    that ID. JSON null is a success.
    Exact duplicates are accepted even across calls. Equality ignores object
    key order and distinguishes booleans, integers, floats and signed zeros.

    Invalid IDs, malformed replies, nonfinite values, foreign IDs and conflicts
    raise ValueError, including those at the end of an otherwise complete batch.
    RetryableError allows partial success. Other callback errors propagate.
    Exhaustion returns explicit missing IDs. At most len(ids) * max_attempts
    ID submissions are issued. An optional positive record limit also bounds the
    number of replies consumed per call, raising ValueError on the first excess.
    """
    if type(max_attempts) is not int or max_attempts <= 0:
        raise ValueError("max_attempts must be a positive integer")
    if max_records_per_attempt is not None and (
            type(max_records_per_attempt) is not int or max_records_per_attempt <= 0):
        raise ValueError("max_records_per_attempt must be a positive integer")
    if isinstance(ids, (str, bytes, bytearray)):
        raise ValueError("pass an iterable of IDs")
    order = tuple(ids)
    # Replacement preserves insertion order. A payload can be null, so use
    # private sentinels to distinguish pending IDs from unknown IDs.
    missing, foreign = object(), object()
    ledger = {}
    for key in order:
        _id(key)
        if key in ledger:
            raise ValueError("duplicate job ID")
        ledger[key] = missing

    pending = order
    remaining = len(pending)
    attempts = submissions = duplicates = 0
    while pending and attempts < max_attempts:
        attempts += 1
        submissions += len(pending)
        try:
            replies = dispatch(pending, attempts)
            if isinstance(replies, (str, bytes, bytearray, Mapping)):
                raise ValueError("expected an iterable of reply pairs")
            try:
                rows = iter(replies)
            except TypeError as exc:
                raise ValueError("expected an iterable of reply pairs") from exc
            for number, pair in enumerate(rows, 1):
                if max_records_per_attempt is not None and number > max_records_per_attempt:
                    raise ValueError("response record limit exceeded")
                if not isinstance(pair, (tuple, list)) or len(pair) != 2:
                    raise ValueError("expected an (id, value) pair")
                key, payload = pair
                _id(key)
                old = ledger.get(key, foreign)
                if old is foreign:
                    raise ValueError("foreign response ID")
                try:
                    if old is missing:
                        ledger[key] = _copy(payload)
                        remaining -= 1
                    else:
                        if not _same(old, payload):
                            raise ValueError("conflicting responses for one ID")
                        duplicates += 1
                except RecursionError as exc:
                    raise ValueError("cyclic or excessively deep JSON payload") from exc
        except RetryableError:
            pass
        # A full success or a completely stalled round needs no ID rescan.
        if not remaining:
            pending = ()
        elif remaining < len(pending):
            pending = tuple(key for key in pending if ledger[key] is missing)
    if pending:
        ledger = {k: v for k, v in ledger.items() if v is not missing}
    return RecoveryResult(ledger, pending, attempts, submissions, duplicates)
