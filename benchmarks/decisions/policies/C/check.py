"""Type-sensitive replay against direct calls. No clocks or external inputs."""

from bisect import bisect_left, bisect_right
import operator
from random import Random

import policy


MAX = (1 << 63) - 1
OPS = (operator.lt, operator.le, operator.gt, operator.ge, operator.eq, operator.ne)


class Ticket:
    __slots__ = ("data", "__weakref__")
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def forbidden(self, *args):
        raise AssertionError("opaque reply inspected or modified")

    __eq__ = __lt__ = __bool__ = __setattr__ = forbidden


def exact(a, b, case):
    if type(a) is not type(b):
        raise AssertionError((case, type(a), type(b)))
    if type(b) is Ticket:
        exact(a.data, b.data, case)
    elif type(b) is tuple:
        if len(a) != len(b):
            raise AssertionError((case, len(a), len(b)))
        for v, w in zip(a, b):
            exact(v, w, case)
    elif a != b:
        raise AssertionError((case, a, b))


def replay(solve, inputs, label=""):
    # Only the harness counts calls. The solver and its result stay unchanged.
    calls = 0

    def counted(x):
        nonlocal calls
        calls += 1
        return solve(x)

    fn = policy.make(counted)
    saved = []
    for i, x in enumerate(inputs):
        value, reference = fn(x), solve(x)
        exact(value, reference, (label, i, x))
        saved.append((value, reference, x))
    for i, (value, reference, x) in enumerate(saved):
        exact(value, reference, (label, "saved", i, x))
    if label:
        print(label, len(inputs), "requests,", len(set(inputs)), "distinct,", calls, "solver calls")
    return calls


def boundaries():
    giant = 1 << 2048
    assert replay(lambda x: None, ()) == 0
    for v in (False, None, 0, (), Ticket((1, False))):
        assert replay(lambda x: v, (MAX, 0, 1, 55, MAX - 1)) == 1
    for k in (-giant, -1, 0, 1, 13, MAX - 1, MAX, MAX + 1, giant):
        values = [i for i in (k, k - 1, k + 1, 0, 1, 12, 13, 14, MAX - 1, MAX)
                  if 0 <= i <= MAX]
        for op in OPS:
            for solve in (lambda x: op(x, k), lambda x: op(k, x)):
                replay(solve, values + values[::-1])
                replay(solve, values[1:] + values)


def nested(seed):
    rng = Random(seed)
    for _ in range(16):
        tests = tuple((rng.choice(OPS), rng.randrange(-3, 70), rng.randrange(2))
                      for _ in range(63))

        def decide(x):
            i = 0
            while i < len(tests):
                op, k, reflected = tests[i]
                branch = op(k, x) if reflected else op(x, k)
                i = 2 * i + (1 if branch else 2)
            return Ticket((i, i % 3 == 0))

        values = list(range(72)) + [MAX, MAX - 1]
        rng.shuffle(values)
        replay(decide, values + values[::-1])


def layout(x):
    if 0 <= x < 640:
        columns = 1
    elif 960 > x:
        columns = 2
    elif x <= 1439:
        columns = 3
    else:
        columns = 4
    guide = 320 * columns + 128
    if guide == x:
        return None
    return Ticket((columns, x > guide, 512 != x))


def independent():
    a = policy.make(layout)
    b = policy.make(lambda x: False if x < 960 else 0)
    for x in (0, 1, 960, 512, MAX, 959, 960, 0):
        exact(a(x), layout(x), ("first", x))
        exact(b(x), False if x < 960 else 0, ("second", x))


def streams():
    replay(layout, tuple(range(2048)), "Responsive layout")
    cuts = tuple(range(1, 2049))

    def price(x):
        return 125 + 5 * bisect_right(cuts, x)

    shuffled = list(range(2048))
    Random(2).shuffle(shuffled)
    replay(price, shuffled, "Shuffled unit bands")
    replay(price, (9, 70, 47, 9, 401, 47) * 100, "Repeated exact keys")
    replay(price, (0, 1, 2, 3, 400, 400, 400, 400, MAX, 0, MAX))

    edges = tuple(range(8, 4097, 8))

    def tier(x):
        return Ticket((bisect_left(edges, x), x == 0))

    # Ensure over 128 successful admissions in scrambled order. Each second
    # query uses a different value in the same band, then we revisit old bands.
    order = list(range(512))
    Random(1).shuffle(order)
    churn = tuple(8 * j + d for j in order + order[::-1] for d in (1, 8))
    replay(tier, churn, "Capacity pressure")

    # Learn one band, cross a long series of misses, return to that band,
    # then move to a new region with several recurring bands.
    mixed = (2, 3) + tuple(range(9, 4000, 8)) + (5, 2, 8) + tuple(range(3000, 3400))
    replay(tier, mixed, "Readmission")


if __name__ == "__main__":
    boundaries()
    nested(1)
    nested(2)
    independent()
    streams()
    print("All direct and retained replies agree, including exact types.")
