"""Short-circuit conjunctions with bounded speculation and no stable test IDs."""

from dataclasses import dataclass
from random import Random


def direct(active, ok):
    for item in active:
        if not ok(item):
            return False
    return True


def _reject(active, ok, skip):
    """Return the first rejection, omitting a test already known to pass."""
    if skip < 0:
        for j, item in enumerate(active):
            if not ok(item):
                return j
    else:
        for j in range(skip):
            if not ok(active[j]):
                return j
        for j in range(skip + 1, len(active)):
            if not ok(active[j]):
                return j
    return -1


@dataclass
class Work:
    calls: int = 0
    octets: int = 0
    reads: int = 0
    writes: int = 0
    drafts: int = 0
    pairs: int = 0
    armed: int = 0
    invalid: int = 0
    gates: int = 0
    vetoes: int = 0
    probes: int = 0
    stops: int = 0
    extra: int = 0


class Predictor:
    """Use depth >= 1 for two observations, or 0 for an eager comparison."""

    def __init__(self, capacity=8, depth=8, allow=None):
        if capacity < 1 or depth < 0:
            raise ValueError("invalid capacity or depth")
        self.table = [None] * capacity
        self.depth = depth
        self.allow = allow
        self.work = Work()

    def accept(self, context, active, ok):
        n = len(active)
        if n < max(2, self.depth):
            return direct(active, ok)
        w = self.work
        slot = context % len(self.table)
        state = self.table[slot]
        w.reads += 1
        skip = -1
        if isinstance(state, int):
            # Nonnegative offsets start at the front, negative ones at the end.
            j = state if state >= 0 else n + state
            if not 0 < j < n:
                w.invalid += 1
            else:
                permitted = True
                if self.allow is not None:
                    w.gates += 1
                    permitted = self.allow(active[j])
                if permitted:
                    w.probes += 1
                    if not ok(active[j]):
                        w.stops += 1
                        return False
                    skip = j
                else:
                    w.vetoes += 1

        first = _reject(active, ok, skip)
        if 0 <= first < skip:
            w.extra += 1

        # A spent prediction cannot also finance the next prediction.
        update = None
        if self.depth == 0:
            if first > 0:
                update = first if first * 2 < n else first - n
        elif not isinstance(state, int) and first + 1 >= self.depth:
            tail = first - n
            if state is not None:
                w.pairs += 1
                front_matches = state[0] == first
                back_matches = state[1] == tail
                if front_matches and (not back_matches or first * 2 < n):
                    update = first
                elif back_matches:
                    update = tail
            if update is None:
                update = (first, tail)
                w.drafts += 1

        if state is not None or update is not None:
            self.table[slot] = update
            w.writes += 1
            if isinstance(update, int):
                w.armed += 1
        return first < 0


# Three examples. Items arrive with ephemeral source labels, ignored by the policy.
def numeric(item):
    return item[1].isdigit()


def clear(item):
    dx, dy, radius = item[1]
    return dx * dx + dy * dy >= radius * radius


def free(item):
    start, end, booked_start, booked_end = item[1]
    return end <= booked_start or booked_end <= start


def short_cell(item):
    # The long and hidden traces contain only cells of length 4 or greater.
    return len(item[1]) <= 4


def rows(kind, seed=1, count=240):
    """Generate one active list at a time. No predictor sees the generator."""
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for t in range(count):
        family = pick(4)
        context = 1032 + 97 * family
        n = 28 + pick(16)
        other = -1
        if kind == "cells":
            bad = n - 2 - family if pick(12) else -1
        elif kind == "discs":
            mode = pick(14)
            bad = -1 if mode == 0 else pick(n) if mode == 1 else 21 + family
            if mode == 2:
                other = pick(10)
        elif kind == "calendar":
            bad = 18 + family if t < count // 2 else n - 5 - family
            if not pick(9):
                bad = -1
        elif kind == "shuffle":
            bad = pick(n)
            context = t * 8
        elif kind == "pass":
            bad = -1
        elif kind in ("cycle", "long"):
            context, n, bad = 0, 16, (7, 7, 0)[t % 3]
        elif kind == "hidden":
            context, n, bad = 0, 16, 7 if t < 2 else 0
        else:
            raise ValueError(kind)

        active = []
        for j in range(n):
            label = t * 64 + j
            if kind == "discs":
                dx = pick(4) if j == bad or j == other else 8 + pick(32)
                payload = (dx, pick(4), 6)
            elif kind == "calendar":
                start = 60 + pick(600)
                offset = pick(8) if j == bad else 30 + pick(25)
                payload = (start, start + 15, start + offset, start + offset + 10)
            elif kind == "cells":
                payload = str(100000 + label).encode("ascii") + (b"x" if j == bad else b"0")
            elif kind == "long" and j == 7 and t % 3 == 2:
                payload = b"9" * 4096
            elif kind == "hidden" and j == 7 and t >= 2:
                payload = b"9" * 4095 + b"x"
            else:
                payload = b"123x" if j == bad else b"1234"
            active.append((label, payload))
        yield t % 13, context, active


def compare(kind, ok, seed=1, count=240):
    eager = Predictor(depth=0)
    learned = Predictor()
    policies = [None, eager, learned]
    if kind in ("long", "hidden"):
        policies.append(Predictor(allow=short_cell))
    outputs = [[] for _ in policies]
    counters = [Work()] + [policy.work for policy in policies[1:]]
    total = 0
    for ticket, context, active in rows(kind, seed, count):
        total += len(active)
        for policy, w, result in zip(policies, counters, outputs):
            def measured(item):
                w.calls += 1
                if ok is numeric:
                    w.octets += len(item[1])
                return ok(item)

            outcome = (direct(active, measured) if policy is None
                       else policy.accept(context, active, measured))
            result.append((ticket, outcome))
    assert all(result == outputs[0] for result in outputs[1:])
    assert learned.work.extra * (2 * learned.depth + 1) <= counters[0].calls
    return total, sum(passed for _, passed in outputs[0]), counters


def demonstrate():
    print("case active accepted policy calls octets reads writes drafts pairs armed "
          "invalid gates vetoes probes stops extra")
    for kind, ok in (("cells", numeric), ("discs", clear), ("calendar", free),
                     ("shuffle", numeric), ("pass", numeric),
                     ("cycle", numeric), ("long", numeric), ("hidden", numeric)):
        total, accepted, counters = compare(kind, ok)
        for name, w in zip(("direct", "eager", "learned", "guarded"), counters):
            print(kind, total, accepted, name, *vars(w).values())


if __name__ == "__main__":
    demonstrate()
