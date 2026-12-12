"""Online choice between direct evaluation and an exact short circuit."""
from dataclasses import dataclass
from math import isfinite
from random import Random
from time import perf_counter_ns

DEFER = object()


def guarded(direct, guard, items):
    """Only the DEFER singleton requests a full computation."""
    return [direct(x) if (value := guard(x)) is DEFER else value for x in items]


@dataclass(slots=True)
class _State:
    checking: bool = False
    pending: tuple | None = None
    wait: int = 0
    span: int = 2
    local: int = 0
    misses: int = 0
    level: float = 0.0
    gain: float = 0.0
    total: int = 0
    checked: int = 0
    pairs: int = 0


class Selector:
    """Keep one policy per context of similar requests. Use sequentially.

    An exact guard returns the answer or DEFER. Both callables should be pure.
    Optional hints map context to an estimate of direct nanoseconds per item.
    Create a new selector to forget the history.
    """

    def __init__(self, direct, guard, *, hints=None, seed=0, clock=perf_counter_ns):
        self.direct, self.guard = direct, guard
        self._clock = clock
        self._rng = Random(seed)
        self._states = {}
        self._hints = {} if hints is None else {k: float(v) for k, v in hints.items()}
        if any(not isfinite(v) or v <= 0 for v in self._hints.values()):
            raise ValueError("cost estimates must be positive and finite")

    def stats(self, context=None):
        """Items, guard attempts and comparisons from completed blocks only."""
        s = self._states.get(context)
        return (s.total, s.checked, s.pairs) if s else (0, 0, 0)

    def _run(self, s, items, checking):
        direct = self.direct
        start = self._clock()
        if checking:
            guard = self.guard
            answers = [direct(x) if (v := guard(x)) is DEFER else v for x in items]
        else:
            answers = [direct(x) for x in items]
        cost = (self._clock() - start) / len(items)
        s.total += len(items)
        if checking:
            s.checked += len(items)
            # The final guard in a block is a cheap change signal only.
            s.misses = s.misses + 1 if v is DEFER else 0
        return answers, cost

    def _learn(self, s, first, a, b, limit=32):
        d, g = (b, a) if first else (a, b)
        # Weight recent per-item savings more heavily. Favor direct on close calls.
        change = d - 1.05 * g
        if s.local:
            # After a change, continue one-item comparisons until the
            # proposed route agrees with the current one four times in a row.
            s.gain = change
            s.local = s.local - 1 if s.checking == (change > 0) else 4
        else:
            s.gain = s.gain / 2 + change
        s.span = 4 if s.checking != (change > 0) else min(limit, s.span * 2)
        s.checking = s.gain > 0
        s.misses = 0
        s.level = g if s.checking else d
        s.wait = 0 if s.local else self._rng.randrange(s.span // 2, s.span)
        s.pairs += 1

    def batch(self, items, context=None):
        """Evaluate a list once in order. Time disjoint blocks on probe batches."""
        n = len(items)
        if not n:
            return []
        s = self._states.get(context)
        if s is None:
            s = self._states[context] = _State()
            if context in self._hints:
                # A prior buys a short trial without forcing a direct batch.
                out, g = self._run(s, items, True)
                d = self._hints[context]
                s.checking = g < 0.95 * d
                s.level = g if s.checking else d
                s.wait = 6
                return out
        if s.wait:
            # A timer pair on every single request can cost more than the work.
            # Singletons between comparisons use the current route untimed.
            if n == 1:
                x = items[0]
                v = self.guard(x) if s.checking else DEFER
                answer = self.direct(x) if v is DEFER else v
                s.total += 1
                s.checked += s.checking
                s.wait -= 1
                return [answer]
            out, cost = self._run(s, items, s.checking)
            s.wait = min(s.wait - 1, 31)
            if s.misses >= 3 or cost > 3 * s.level or s.level > 3 * cost:
                s.wait, s.span, s.local = 0, 2, 4
            else:
                s.level += (cost - s.level) / 8
            return out

        # For a singleton, use the next nonempty call in this context.
        if s.pending is not None:
            first, a = s.pending
            s.pending = None
            out, b = self._run(s, items[:1], not first)
            # With one item per call, comparisons consume a larger share.
            self._learn(s, first, a, b, limit=128)
            end = 1
        else:
            first = bool(self._rng.getrandbits(1))
            if n == 1:
                out, a = self._run(s, items, first)
                s.pending = first, a
                return out
            width = 1 if s.local else min(4, n // 2)
            i = self._rng.randrange(n - 2 * width + 1) if s.pairs and not s.local else 0
            mid, end = i + width, i + 2 * width
            out = self._run(s, items[:i], s.checking)[0] if i else []
            left, a = self._run(s, items[i:mid], first)
            right, b = self._run(s, items[mid:end], not first)
            out.extend(left)
            out.extend(right)
            self._learn(s, first, a, b)
        if end < n:
            out.extend(self._run(s, items[end:], s.checking)[0])
        return out
