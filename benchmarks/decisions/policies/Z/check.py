"""Small deterministic comparisons against normal integer calls."""

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from gc import collect
from operator import eq, ge, gt, le, lt, ne
from random import Random
from weakref import ref

from policy import _Trace, _engine, make


MAX = (1 << 63) - 1
HUGE = 1 << 8096
OPS = (lt, le, gt, ge, eq, ne)


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("A reply was compared")


TOKEN = Opaque()
OTHER = Opaque()


class Counted:
    """External test meter. The underlying procedure remains pure."""

    def __init__(self, solve):
        self.solve = solve
        self.calls = 0

    def __call__(self, x):
        self.calls += 1
        return self.solve(x)


def same(a, b):
    if type(a) is not type(b):
        return False
    if a is b:
        return True
    if type(a) is Opaque:
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def check(name, solve, values, *, show=False, expected_calls=None):
    meter = Counted(solve)
    query = make(meter)
    saved = []
    for i, x in enumerate(values):
        actual = query(x)
        expected = solve(x)
        if not same(actual, expected):
            raise AssertionError((name, i, x, actual, expected))
        saved.append((x, actual))
    del query
    for x, actual in saved:
        if not same(actual, solve(x)):
            raise AssertionError(("saved", name, x))
    if expected_calls is not None and meter.calls != expected_calls:
        raise AssertionError((name, meter.calls, expected_calls))
    if show:
        # Replay with the same algorithm and meter its constructor separately.
        probes = Counted(_Trace)
        replay_meter = Counted(solve)
        replay = _engine(replay_meter, probes)
        for x, expected in saved:
            if not same(replay(x), expected):
                raise AssertionError(("metered replay", name, x))
        if replay_meter.calls != meter.calls:
            raise AssertionError(("metered count", name, replay_meter.calls, meter.calls))
        print(f"{name:<27} {len(values):6d} {len(set(values)):9d}"
              f" {meter.calls:8d} {probes.calls:8d}")
    return len(values)


def all_comparisons():
    total = 0
    for k in (-HUGE, -1, 0, 1, 2, 41, MAX - 1, MAX, MAX + 1, HUGE):
        xs = sorted({0, 1, 2, 40, 41, 42, MAX - 1, MAX} |
                    {n for n in (k - 1, k, k + 1) if 0 <= n <= MAX})
        for op in OPS:
            for reverse in (False, True):
                def decision(x):
                    return op(k, x) if reverse else op(x, k)

                for i, first in enumerate(xs):
                    total += check((op, reverse, k, first), decision, xs[i:] + xs[:i])
    return total


def random_trees():
    rng = Random(6187)
    total = 0
    for case in range(48):
        levels = []
        for _ in range(rng.randrange(1, 14)):
            choices = (-HUGE, HUGE, MAX, -1, MAX - 2, rng.randrange(64), rng.randrange(64))
            levels.append((rng.choice(OPS), rng.randrange(2),
                           tuple(rng.choice(choices) for _ in range(4))))

        def classify(x):
            path = 1
            for op, reverse, bounds in levels:
                k = bounds[path & 3]
                branch = op(k, x) if reverse else op(x, k)
                path = 2 * path + branch
            return path, (False, None, TOKEN, 0)[path & 3]

        xs = list(range(64)) + [MAX, MAX - 1, MAX - 2, MAX - 3]
        rng.shuffle(xs)
        total += check(("tree", case), classify, xs + xs[::-1])
    return total


def nested(x):
    if -HUGE < x <= MAX:
        if 17 != x and x != 31:
            if 12 < x < 45:
                cut = 22 if x <= 29 else 39
                return TOKEN if cut <= x else None
            return 0 if MAX == x else False
        return OTHER if 17 == x else ()
    return True


def interleave():
    def opposite(x):
        if x == 17 or x >= MAX - 1:
            return False
        if x < 28:
            return None
        return OTHER

    engines = (make(nested), make(opposite))
    direct = (nested, opposite)
    saved = []
    for i, x in enumerate(([16, 18, 30, 32, 17, 31, MAX, MAX - 1] +
                           list(range(56))) * 3):
        for j in (i % 2, 1 - i % 2):
            answer = engines[j](x)
            if not same(answer, direct[j](x)):
                raise AssertionError(("interleaving", i, j, x))
            saved.append((j, x, answer))
    del engines
    for j, x, answer in saved:
        if not same(answer, direct[j](x)):
            raise AssertionError(("after release", j, x))
    return len(saved)


@dataclass(frozen=True)
class Ticket:
    value: int
    __hash__ = None


def lifetime():
    # Weak references let us count live replies without keeping them alive.
    def ticket(x):
        if x < 512:
            return Ticket(bisect_left(range(512), x))
        return Ticket(bisect_right(range(512, 8192, 16), x) + 512)

    query = make(ticket)
    refs = []
    for x in list(range(512)) + list(range(512, 8192, 16)):
        reply = query(x)
        if not same(reply, ticket(x)):
            raise AssertionError(("ticket", x))
        refs.append(ref(reply))
        del reply
    collect()
    live = sum(r() is not None for r in refs)
    if live > 128:
        raise AssertionError(("capacity", live))
    del query
    collect()
    if any(r() is not None for r in refs):
        raise AssertionError("Retained a ticket after release")
    print(f"Live tickets at end {live}, after release 0")
    return len(refs)


# A shipping service returns the available carrier options as a bit set.
OFFERS = tuple((1 << j, (j % 32) * 64, (33 + (13 * j + j // 32) % 32) * 64)
               for j in range(96))


def eligible(x):
    options = 0
    for bit, lower, upper in OFFERS:
        if lower <= x < upper:
            options |= bit
    return options


CUTS = tuple(range(8192))
TIERS = tuple(range(0, 8257, 64))


def individual(x):
    return bisect_right(CUTS, x)


def tier(x):
    return bisect_right(TIERS, x)


def mixed(x):
    if x < 4096:
        return individual(x)
    return tier(x), TOKEN


def main():
    n = all_comparisons() + random_trees() + interleave() + lifetime()
    check("no calls", nested, [], expected_calls=0)
    rng = Random(112394)
    print("Example                     direct  distinct   policy   traced")
    n += check("no observations", lambda x: None, [0, MAX, 1, 44] * 64,
               show=True, expected_calls=1)
    n += check("holes and nested branches", nested,
               [16, 18, 30, 32, 17, 31] + list(range(56)) * 5, show=True)
    n += check("shipping in order", eligible, range(4096), show=True)
    xs = list(range(4096))
    rng.shuffle(xs)
    n += check("shipping shuffled", eligible, xs, show=True)
    n += check("repeated exact queries", individual, xs[:48] * 16, show=True,
               expected_calls=48)
    n += check("shuffled singletons", individual, xs, show=True,
               expected_calls=len(xs))
    cycle = [64 * i + step for step in range(8) for i in range(129)]
    n += check("129 cyclic tiers", tier, cycle, show=True)
    # Alternate sparse singleton traffic with dense new values in wider bands.
    changes = []
    for i in range(5):
        changes.extend(xs[192 * i:192 * (i + 1)])
        base = 4096 + i * 640
        changes.extend(range(base, base + 640))
        changes.extend(range(base + 639, base - 1, -1))
    n += check("changing locality", mixed, changes, show=True)
    # Keep a small set of wider bands busy during a scan of unique keys.
    blend = []
    for x in xs[:1536]:
        blend.extend((x, 4096 + rng.randrange(512), 7680 + rng.randrange(512)))
    n += check("interleaved scan", mixed, blend, show=True)
    print(f"Passed {n} online answers plus saved answer checks")


if __name__ == "__main__":
    main()
