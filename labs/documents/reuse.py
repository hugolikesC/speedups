"""Lossless revision layouts and exact memoization of deterministic text work.

Every block is valid UTF-8 and is identified by its full contents. No implicit
normalization, line-ending conversion, delimiter insertion, or output sorting.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import Executor, as_completed
from dataclasses import dataclass, field
from threading import Lock
from typing import Protocol

if __package__:
    from .cache import CacheConflict
    from .chunking import split_anchor, split_cdc, split_fixed
else:
    from cache import CacheConflict
    from chunking import split_anchor, split_cdc, split_fixed


@dataclass(frozen=True)
class Policy:
    mode: str = "anchor"
    minimum: int = 1024
    target: int = 2048
    maximum: int = 4096
    lookahead: int = 8

    def __post_init__(self):
        if self.mode not in ("anchor", "cdc", "fixed", "paragraph"):
            raise ValueError("expected anchor, cdc, fixed, or paragraph")
        if any(type(n) is not int for n in
               (self.minimum, self.target, self.maximum, self.lookahead)):
            raise TypeError("chunk parameters must be integers")
        if not 1 <= self.minimum <= self.target <= self.maximum or self.maximum < 4:
            raise ValueError("require 1 <= minimum <= target <= maximum, maximum >= 4")
        if self.lookahead < 0:
            raise ValueError("negative lookahead")


_PARAGRAPH_END = re.compile(rb"\n(?:\r?\n)+")


def _split(data: bytes, policy: Policy) -> Iterator[bytes]:
    if not data:
        return
    if policy.mode == "fixed":
        yield from split_fixed(data, policy.maximum)
        return

    def chunks(part):
        if len(part) <= policy.minimum:
            if not part.isascii():
                part.decode("utf-8")
            yield part
            return
        split = split_cdc if policy.mode == "cdc" else split_anchor
        yield from split(part, policy.minimum, policy.target, policy.maximum)

    if policy.mode != "paragraph":
        yield from chunks(data)
        return
    # Keep every blank-line separator with the paragraph it terminates.
    # A long paragraph can still benefit from resynchronization after edits.
    start = 0
    for end in _PARAGRAPH_END.finditer(data):
        yield from chunks(data[start:end.end()])
        start = end.end()
    if start < len(data):
        yield from chunks(data[start:])


@dataclass(frozen=True)
class Layout:
    policy: Policy
    unique: tuple[bytes, ...]
    order: tuple[int, ...]
    aligned_bytes: int
    _checked_utf8: bool = field(default=False, init=False, compare=False, repr=False)

    def blocks(self) -> Iterator[bytes]:
        for i in self.order:
            yield self.unique[i]

    def verify(self, data: bytes) -> None:
        """Check exact coverage, including repeated occurrences and order."""
        if type(data) is not bytes or any(type(b) is not bytes for b in self.unique):
            raise TypeError("expected UTF-8 bytes")
        if type(self.aligned_bytes) is not int or not 0 <= self.aligned_bytes <= len(data):
            raise ValueError("invalid aligned byte count")
        if not self._checked_utf8:
            for block in self.unique:
                if not block.isascii():
                    block.decode("utf-8")
        at = 0
        for i in self.order:
            if type(i) is not int or not 0 <= i < len(self.unique):
                raise ValueError("invalid occurrence index")
            block = self.unique[i]
            if not block or len(block) > self.policy.maximum or not data.startswith(block, at):
                raise ValueError("invalid or mismatched block")
            at += len(block)
        if at != len(data):
            raise ValueError("incomplete document coverage")
        if len(set(self.unique)) != len(self.unique) or len(set(self.order)) != len(self.unique):
            raise ValueError("noncanonical distinct block table")


def _matching_blocks(data, old, order, minimum, window) -> Iterator[tuple[int, int, bytes]]:
    """Yield (old occurrence, new byte offset, block) in order without overlap."""
    i, j = 0, len(order)
    left, right = 0, len(data)
    while i < j:
        block = old[order[i]]
        if len(block) < minimum or not data.startswith(block, left):
            break
        yield i, left, block
        left += len(block)
        i += 1
    while i < j:
        block = old[order[j-1]]
        if len(block) < minimum or not data.endswith(block, left, right):
            break
        right -= len(block)
        j -= 1
    # Bound the search per old block, even for entirely unrelated documents.
    # On a match the next expected offset incorporates all preceding shifts.
    guess = left
    if window:
        consecutive_misses = 0
        for k in range(i, j):
            block = old[order[k]]
            n = len(block)
            if guess-window > right:
                break
            if n >= minimum:
                lo, hi = max(left, guess-window), min(right, guess+window+n)
                if left+n <= right and data.startswith(block, left):
                    pos = left
                elif guess+n <= right and data.startswith(block, guess):
                    pos = guess
                else:
                    pos = data.find(block, lo, hi)
                if pos >= 0:
                    yield k, pos, block
                    left = guess = pos+n
                    consecutive_misses = 0
                    continue
                consecutive_misses += 1
                if consecutive_misses == 4:
                    break  # fall back to normal chunking after a large rewrite
            guess += n
    for k in range(j, len(order)):
        block = old[order[k]]
        yield k, right, block
        right += len(block)


def layout(data: bytes, policy: Policy = Policy(), *, previous: Layout | None = None) -> Layout:
    """Make a lossless block table. Previous layouts are optional hints."""
    if type(data) is not bytes:
        raise TypeError("data must be UTF-8 bytes")
    if previous is not None and not isinstance(previous, Layout):
        raise TypeError("previous must be a Layout")
    if previous is not None and previous.policy != policy:
        previous = None
    indices: dict[bytes, int] = {}
    order: list[int] = []
    aligned = start = 0

    def add(block):
        order.append(indices.setdefault(block, len(indices)))

    if previous is not None:
        # Avoid propagating tiny fragments across every subsequent edit.
        matches = _matching_blocks(data, previous.unique, previous.order,
                                   min(128, policy.minimum), policy.maximum*policy.lookahead)
        for _, at, matched in matches:
            if at != start:
                for part in _split(data[start:at], policy):
                    add(part)
            add(matched)
            aligned += len(matched)
            start = at+len(matched)
    for part in _split(data[start:], policy):
        add(part)
    plan = Layout(policy, tuple(indices), tuple(order), aligned)
    # Every fresh block passed a splitter's strict decoder. An exact match
    # against immutable, validated previous bytes inherits that guarantee.
    if previous is None or previous._checked_utf8:
        object.__setattr__(plan, "_checked_utf8", True)
    plan.verify(data)
    return plan


class Cache(Protocol):
    def get_many(self, namespace: bytes, payloads: Iterable[bytes]) -> dict[bytes, bytes]: ...
    def put_many(self, namespace: bytes, entries: dict[bytes, bytes]) -> None: ...


class MemoryCache:
    """Thread-safe, unbounded cache. Drop the instance to release its entries."""

    def __init__(self):
        self._values: dict[bytes, dict[bytes, bytes]] = {}
        self._lock = Lock()

    def get_many(self, namespace, payloads):
        payloads = tuple(payloads)
        if type(namespace) is not bytes or any(type(k) is not bytes for k in payloads):
            raise TypeError("expected byte keys")
        with self._lock:
            available = self._values.get(namespace, {})
            return {p: available[p] for p in payloads if p in available}

    def put_many(self, namespace, entries):
        if type(namespace) is not bytes:
            raise TypeError("expected byte keys and values")
        # Capture the same public items for validation, conflict checks and
        # publication. dict.update can bypass a subclass's items() method.
        batch = entries.copy() if type(entries) is dict else dict(entries.items())
        if any(type(k) is not bytes or type(v) is not bytes for k, v in batch.items()):
            raise TypeError("expected byte keys and values")
        with self._lock:
            available = self._values.setdefault(namespace, {})
            for block, value in batch.items():
                if block in available and available[block] != value:
                    raise CacheConflict("different response for an existing document block")
            available.update(batch)


@dataclass(frozen=True)
class Stats:
    input_bytes: int
    occurrences: int
    distinct: int
    cache_hits: int
    calls: int
    processed_bytes: int
    aligned_bytes: int

    @property
    def reused_bytes(self):
        return self.input_bytes-self.processed_bytes


@dataclass(frozen=True)
class Revision:
    namespace: bytes
    layout: Layout
    values: tuple[bytes, ...]
    stats: Stats

    def outputs(self) -> Iterator[bytes]:
        """One value per original occurrence, including empty results."""
        for i in self.layout.order:
            yield self.values[i]

    def join(self) -> bytes:
        return b"".join(self.outputs())


def _transform(missing, worker, executor):
    if executor is None:
        fresh = {b: worker(b) for b in missing}
    else:
        pending = {}
        fresh = {}
        try:
            for b in missing:
                pending[executor.submit(worker, b)] = b
            for future in as_completed(pending):
                fresh[pending[future]] = future.result()
        except BaseException:
            for future in pending:
                future.cancel()
            raise
    if len(fresh) != len(missing) or any(type(x) is not bytes for x in fresh.values()):
        raise TypeError("expected one byte result per distinct input")
    return fresh


def _evaluate(plan, size, worker, namespace, cache, previous, executor):
    if type(namespace) is not bytes or not namespace:
        raise ValueError("supply a nonempty byte namespace for this worker and settings")
    hits = {}
    if previous is not None and previous.namespace == namespace:
        hits = dict(zip(previous.layout.unique, previous.values, strict=True))
    missing = [b for b in plan.unique if b not in hits]
    if cache is not None and missing:
        hits.update(cache.get_many(namespace, missing))
        missing = [b for b in missing if b not in hits]
    if any(type(value) is not bytes for value in hits.values()):
        raise TypeError("cache values must be bytes")
    fresh = _transform(missing, worker, executor)
    values = tuple(hits[b] if b in hits else fresh[b] for b in plan.unique)
    if fresh and cache is not None:
        cache.put_many(namespace, fresh)
    stats = Stats(size, len(plan.order), len(plan.unique), len(plan.unique)-len(missing),
                  len(missing), sum(map(len, missing)), plan.aligned_bytes)
    return Revision(namespace, plan, values, stats)


def process(data: bytes, worker: Callable[[bytes], bytes], *,
            namespace: bytes, cache: Cache | None = None,
            policy: Policy = Policy(), previous: Layout | Revision | None = None,
            executor: Executor | None = None) -> Revision:
    """Compute each distinct missing block once and replay every occurrence.

    Require a pure deterministic worker and a namespace identifying all other
    inputs. Join only when worker(x+y) == worker(x)+worker(y) at every cut.
    A previous Layout supplies alignment hints. A previous Revision also
    supplies matching results if the namespace is unchanged.
    """
    old = previous if isinstance(previous, Revision) else None
    plan = layout(data, policy, previous=old.layout if old else previous)
    return _evaluate(plan, len(data), worker, namespace, cache, old, executor)


@dataclass(frozen=True)
class Edit:
    """Replace the byte interval [start, stop) of the original input."""
    start: int
    stop: int
    replacement: bytes


def patch(previous: Revision, edits: Iterable[Edit], worker: Callable[[bytes], bytes], *,
          namespace: bytes, cache: Cache | None = None,
          executor: Executor | None = None) -> Revision:
    """Apply sorted nonoverlapping byte edits to a revision produced here.

    Advance once through the old occurrence index. Rechunk modified regions
    and short fragments. Intact long blocks are kept as references. A full
    rewrite or a stream of tiny fragments can use space linear in the input.
    Edits must respect scalar boundaries.
    """
    old = previous.layout
    policy = old.policy
    size = previous.stats.input_bytes
    delta = aligned = pos = base = idx = 0
    indices: dict[bytes, int] = {}
    order: list[int] = []
    pending = bytearray()

    def add(block):
        order.append(indices.setdefault(block, len(indices)))

    def flush():
        if pending:
            for part in _split(bytes(pending), policy):
                add(part)
            pending.clear()

    def advance(end, keep):
        nonlocal pos, base, idx, aligned
        while pos < end:
            block = old.unique[old.order[idx]]
            lo = pos-base
            hi = min(end-base, len(block))
            if hi < len(block) and block[hi] & 0xC0 == 0x80:
                raise ValueError("edit splits a UTF-8 scalar")
            if keep:
                if lo == 0 and hi == len(block) and len(block) >= min(128, policy.minimum):
                    flush()
                    add(block)
                    aligned += len(block)
                else:
                    pending.extend(block[lo:hi])
            pos = base+hi
            if hi == len(block):
                base = pos
                idx += 1

    for edit in edits:
        if not isinstance(edit, Edit) or type(edit.start) is not int or type(edit.stop) is not int:
            raise TypeError("expected an Edit with integer byte offsets")
        if not pos <= edit.start <= edit.stop <= size:
            raise ValueError("unordered, overlapping, or out-of-range edit")
        if type(edit.replacement) is not bytes:
            raise TypeError("replacement must be UTF-8 bytes")
        if not edit.replacement.isascii():
            edit.replacement.decode("utf-8")
        advance(edit.start, True)
        advance(edit.stop, False)
        pending.extend(edit.replacement)
        delta += len(edit.replacement) - (edit.stop-edit.start)
    advance(size, True)
    flush()
    plan = Layout(policy, tuple(indices), tuple(order), aligned)
    if old._checked_utf8:
        object.__setattr__(plan, "_checked_utf8", True)
    if sum(map(len, plan.blocks())) != size+delta:
        raise ValueError("edit coverage mismatch")
    return _evaluate(plan, size+delta, worker, namespace, cache, previous, executor)
