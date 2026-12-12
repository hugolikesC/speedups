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
        seq = items if type(items) in (list, tuple) else tuple(items)
        n = len(seq)
        fn, key = self._fn, self._key
        if n < 2:
            result = list(map(fn, seq))
            self.last = MapStats("direct" if n else "empty", n, n, 0, 0)
            return result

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
            head_keys = list(map(key, head))
            first = {}
            for k, value in zip(head_keys, head):
                first.setdefault(k, value)
            keys = list(first)
            args = list(first.values())
        t1 = perf_counter_ns()
        calculated = list(map(fn, args))
        elapsed = perf_counter_ns() - t1
        distinct = len(keys)
        cache = _Memo(zip(keys, calculated))
        out = [cache[k] for k in head_keys]
        if m == n:
            self.last = MapStats("sample", n, distinct, m, distinct)
            return out

        # A very expensive function can repay a lookup even when the first
        # repeated key is beyond the sample. These are heuristics, never a
        # correctness condition. The minimum lookup estimate absorbs noise on
        # small pilots. Sampling time includes key extraction and grouping.
        cost = elapsed / distinct
        lookup = max(70, (t1 - t0) / m)
        repeated = m - distinct
        # One fast call among many equal keys is a noisy timing sample.
        # Inspect disjoint stretches of the tail without evaluating the function.
        if n >= 512 and distinct < m // 2 and cost < 64 * lookup:
            observed = set()
            for end in (n // 3, 2 * n // 3, n):
                block = seq[end - 24:end]
                observed.update(block if key is None else map(key, block))
            repeated = (72 - len(observed)) * m / 72
        expensive = cost >= (64 if distinct < 4 else 16) * lookup
        use_cache = expensive or repeated * cost >= 1.5 * m * lookup
        if not use_cache:
            out.extend(map(fn, remaining))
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
        self.last = MapStats("reuse", n, len(cache), m, distinct)
        return cast(list[V], out)
