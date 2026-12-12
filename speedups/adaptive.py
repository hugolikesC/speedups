"""Choose between direct evaluation and exact reuse within one finite batch."""
from __future__ import annotations

from itertools import islice
from time import perf_counter_ns
from typing import Callable, Generic, Hashable, Iterable, Iterator, NamedTuple, TypeVar, cast

T = TypeVar("T")
V = TypeVar("V")


class MapStats(NamedTuple):
    """Observed work for the most recent successful batch."""

    strategy: str
    inputs: int
    evaluations: int
    sampled: int
    sampled_distinct: int

    @property
    def avoided(self) -> int:
        return self.inputs - self.evaluations


def _check_count(actual: int, expected: int) -> None:
    # A Python map iterator treats StopIteration from a callback as the
    # end of the input. Never accept or cache a silently truncated answer.
    if actual != expected:
        raise RuntimeError("a callback raised StopIteration or the input changed")


class _Memo(dict):
    """Resolve missing keys in order while keeping hits in dictionary code."""

    __slots__ = ("load",)

    def __missing__(self, item):
        self[item] = answer = self.load(item)
        return answer


class AdaptiveMap(Generic[T, V]):
    """Run a pure function, sharing equal-key results when that looks worthwhile.

    Each call consumes a finite batch. Keys must be stable and hashable. The
    default key is the argument itself under Python dictionary equality. Equal
    keys must have interchangeable immutable results. Neither timings nor
    results carry over to the next call. The input must stay stable during use.
    """

    def __init__(self, fn: Callable[[T], V], *, key: Callable[[T], Hashable] | None = None):
        self._fn = fn
        self._key = key
        self.last = MapStats("empty", 0, 0, 0, 0)

    def stream(self, items: Iterable[T], *, batch_size: int = 4096) -> Iterator[V]:
        """Read bounded chunks, reconsider the strategy and forget results per chunk.

        Each chunk is evaluated before yielding its first result. The last
        statistics refer to the most recent successful chunk.
        """
        if type(batch_size) is not int or batch_size < 1:
            raise ValueError("batch_size must be a positive integer")
        iterator = iter(items)
        while batch := tuple(islice(iterator, batch_size)):
            yield from self(batch)

    def __call__(self, items: Iterable[T]) -> list[V]:
        try:
            return self._evaluate(items)
        except StopIteration as exc:
            # An outer map treats this sentinel as normal completion. A
            # callback error must never discard the remaining batches.
            raise RuntimeError("a callback raised StopIteration") from exc

    def _evaluate(self, items: Iterable[T]) -> list[V]:
        seq = items if type(items) is list or type(items) is tuple else tuple(items)
        n = len(seq)
        fn, key = self._fn, self._key
        if n < 2:
            result = [fn(value) for value in seq]
            self.last = MapStats("direct" if n else "empty", n, n, 0, 0)
            return result

        if n <= 64 and key is None:
            # Short batches have no tail to predict. Reuse without timing.
            cache = _Memo()
            cache.load = fn
            out = list(map(cache.__getitem__, seq))
            _check_count(len(out), n)
            self.last = MapStats("sample", n, len(cache), n, len(cache))
            return out

        # Use real input, never speculative extra executions. The pilot keeps
        # the first argument representing each key and evaluates in that order.
        m = min(n, 64)
        remaining = iter(seq)
        head = list(islice(remaining, m))
        t0 = perf_counter_ns()
        if key is None:
            head_keys = head
            unique = dict.fromkeys(head)
            keys = list(unique)
            args = keys
        else:
            head_keys = [key(item) for item in head]
            first = {}
            for k, value in zip(head_keys, head):
                first.setdefault(k, value)
            keys = list(first)
            args = list(first.values())
        t1 = perf_counter_ns()
        calculated = list(map(fn, args))
        elapsed = perf_counter_ns() - t1
        distinct = len(keys)
        _check_count(len(calculated), distinct)
        cache = _Memo(zip(keys, calculated))
        out = [cache[k] for k in head_keys]
        if m == n:
            self.last = MapStats("sample", n, distinct, m, distinct)
            return out

        # Estimate savings per remaining item. Timing one distinct call
        # overstates its cost, so give the probe a fixed setup allowance.
        cost = max(0, elapsed - 200) / distinct
        lookup = max(60, (t1 - t0) / m)
        use_cache = False
        if cost >= 1.25 * lookup:
            # Use at most 512 additional keys, with no more calls to fn.
            # Count only hits with an earlier observed predecessor. Unseen
            # predecessors and unevenly distributed repeats can bias this.
            seen = set(keys)
            tail_size = n - m
            if tail_size <= 512:
                block = seq[m:]
                seen.update(block if key is None else [key(x) for x in block])
                checked = tail_size
            else:
                for i in range(1, 9):
                    end = m + i * tail_size // 8
                    block = seq[end - 64:end]
                    seen.update(block if key is None else [key(x) for x in block])
                checked = 512
            hits = checked - (len(seen) - distinct)
            use_cache = cost * hits >= 1.25 * lookup * checked
        if not use_cache:
            out.extend(map(fn, remaining))
            _check_count(len(out), n)
            self.last = MapStats("direct", n, distinct + n - m, m, distinct)
            return out

        if key is None:
            cache.load = fn
            out.extend(map(cache.__getitem__, remaining))
        else:
            missing = object()
            get = cache.get
            append = out.append
            for item in remaining:
                k = key(item)
                existing = get(k, missing)
                if existing is missing:
                    existing = cache[k] = fn(item)
                append(existing)
        _check_count(len(out), n)
        self.last = MapStats("reuse", n, len(cache), m, distinct)
        return cast(list[V], out)
