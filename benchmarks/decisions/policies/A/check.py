"""Direct differential checks and a call counter outside each decision rule."""

from bisect import bisect_right
from operator import eq, ge, gt, le, lt, ne
from random import Random

from policy import make


MAX = (1 << 63) - 1
BIG = 1 << 8192
OPS = (lt, le, eq, ne, ge, gt)


class Reply:
    __slots__ = ("content",)
    __hash__ = None

    def __init__(self, content):
        object.__setattr__(self, "content", content)

    def forbidden(self, *args):
        raise AssertionError("reply compared, truth tested or changed")

    __eq__ = __lt__ = __bool__ = __setattr__ = __delattr__ = forbidden


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is Reply:
        return same(a.content, b.content)
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def exercise(rule, stream, name=None):
    calls = 0

    def counted(x):
        nonlocal calls
        calls += 1
        return rule(x)

    query = make(counted)
    saved = []
    for i, x in enumerate(stream):
        want = rule(x)
        got = query(x)
        if not same(got, want):
            raise AssertionError((name, i, x))
        saved.append((got, want))
    assert all(same(got, want) for got, want in saved)
    if name:
        print(name, "requests", len(saved), "distinct", len(set(stream)), "evaluations", calls)
    return calls


def boundaries():
    points = (0, 1, 2, 11, 12, 13, MAX // 2, MAX - 1, MAX)
    assert exercise(lambda x: None, ()) == 0
    for value in (None, False, 0, Reply(())):
        assert exercise(lambda x: value, points) == 1
    for op in OPS:
        for b in (-BIG, -1, 0, 1, 12, MAX - 1, MAX, MAX + 1, BIG):
            for reverse in (False, True):
                def decide(x):
                    return op(b, x) if reverse else op(x, b)
                for start in points:
                    exercise(decide, (start,) + points + points[::-1])


def nested():
    for seed in (1, 2):
        rng = Random(seed)
        limits = (-BIG, -1, 0, MAX, BIG) + tuple(range(64))
        for _ in range(24):
            nodes = tuple((rng.choice(OPS), rng.choice(limits), rng.randrange(2))
                          for _ in range(127))

            def decide(x):
                path = 0
                for depth in range(7):
                    op, bound, reverse = nodes[path]
                    yes = op(bound, x) if reverse else op(x, bound)
                    path = 2 * path + 1 + yes
                return Reply((path, path % 2 == 0))

            points = list(range(66)) + [MAX - 1, MAX]
            rng.shuffle(points)
            exercise(decide, points + points[::-1])


def layout(x):
    if x < 320:
        return None
    if 320 <= x < 640:
        return False
    if 768 == x:
        return 0
    columns = 2 if x < 960 else 3
    if x != 1440 and x >= columns * 400:
        return Reply((columns, True))
    return Reply((columns, False))


def streams():
    exercise(layout, range(4096), "resizing")
    exercise(lambda x: x >= 8, (2, 9, 7, 8) * 256, "two cheap bands")
    cuts = tuple(range(1, 2049))

    def lookup(x):
        return bisect_right(cuts, x) % 5

    shuffled = list(range(2048))
    Random(2).shuffle(shuffled)
    exercise(lookup, shuffled, "distinct singleton lookups")
    exercise(lookup, tuple(range(23)) * 50, "recurring singletons")
    exercise(lookup, shuffled + [11] * 96 + shuffled[:32], "change in locality")

    # Alternate singletons and wide bands, revisiting both after evictions.
    edges = tuple(5*i + offset for i in range(224) for offset in (0, 1))
    sweep = [5*i + offset for i in range(224) for offset in (0, 0, 1, 4)]
    exercise(lambda x: Reply(bisect_right(edges, x) % 17), sweep + sweep[::-1], "turnover")

    # A bypassed exact point at 3 later becomes the start of a wider proof.
    jumps = (1, 2, 3) + tuple(range(7, 632, 4))
    overlap = [0, 1, 2, 3, 5, 4, 3] + [i for i in range(7, 632) for _ in range(2)]
    exercise(lambda x: Reply(bisect_right(jumps, x)), overlap + overlap[::-1])

    def other(x):
        if 12 != x and x != 768:
            return Reply(x <= 640)
        return None

    a, b = make(layout), make(other)
    saved = []
    for x in (0, 11, 13, 12, 320, 640, 639, 768, 769, MAX, 1440, 1441) * 4:
        saved.append((a(x), layout(x)))
        saved.append((b(x), other(x)))
    assert all(same(old, want) for old, want in saved)


if __name__ == "__main__":
    boundaries()
    nested()
    streams()
    print("PASS comparisons, reflected order, nested paths, independent engines and saved replies")
