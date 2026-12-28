"""Independent deterministic comparison programs. A program returns (reply, source comparisons)."""

import operator

MAX = (1 << 63) - 1
HUGE = (1 << 913) + 109
PIVOT = (1 << 53) + 1
OPS = (operator.lt, operator.le, operator.eq, operator.ne, operator.gt, operator.ge)


class OpaqueUse(TypeError):
    pass


def forbidden(*args):
    raise OpaqueUse("opaque reply")


class Token:
    """An immutable value with no hash, equality or truth operation."""
    __slots__ = ("tag", "__weakref__")
    __hash__ = None
    __setattr__ = __delattr__ = __eq__ = __ne__ = __bool__ = forbidden

    def __init__(self, tag):
        object.__setattr__(self, "tag", tag)


class Falsy(Token):
    __slots__ = ()

    def __bool__(self):
        return False


def edges(k):
    inside = tuple(v for d in (-2, 2, -1, 1, 0, -1, 0, 1, 0)
                   if 0 <= (v := k+d) <= MAX)
    return inside + (0, MAX, 1, MAX-1, 2, MAX-2, 0, 1 << 62, MAX)


def fill(xs, n=384):
    return (xs * (n // len(xs) + 1))[:n]


def relation(op, k, reflected):
    def solve(x):
        return (op(k, x) if reflected else op(x, k)), 1
    return solve


def dependent(x):
    # Route comparisons choose both the next threshold and the branch shape.
    cut = PIVOT if x < (1 << 62) else MAX-3
    if cut != x:
        step = cut-1 if x <= cut else cut+1
        return (x != step, step >= x, step == x, x < cut, x >= cut, step < x), 9
    return (cut > x, cut <= x, x == cut), 5


def chains(x):
    # Every first inequality here is true throughout the allowed domain.
    return (-HUGE < x <= 1, HUGE >= x > MAX-2, 0 <= x < 13,
            MAX >= x >= 12, -1 != x != 7, 0 <= x == 9, x == MAX, 0 == x), 14


def short(x):
    if x < 5:
        low = x < 1
        return (low or x >= 3), 2 if low else 3
    if 19 > x:
        special = x != 13
        return (not (special and 15 < x)), 4 if special else 3
    return False, 2


def holes(x):
    for i, k in enumerate((PIVOT, 0, 1, 3, 5, 6, 13, MAX, MAX-1, MAX-3)):
        if not (k != x):
            return (None, 0, False, (), b"", "", 1, True, (0, False), (False, 0))[i], i+1
    return (b"", "", None, False, (), (0,)), 10


def opaque(x):
    if x == 7:
        return Token(121), 1
    if MAX-1 <= x:
        return Falsy(47), 2
    return (Token(9), Falsy(39), False) if x < PIVOT else Falsy(11), 3


def repeated(x):
    # Many real comparisons, including strictness changes and repeated bounds.
    result = 0
    for i in range(64):
        gate = PIVOT + (i if i < x else -i)
        result += (gate < x) + (x != gate)
    return result, 192


def buckets(x):
    # Search 1024 wide intervals. Return a permuted label, never the setting.
    lo, hi = 0, 1023
    while lo < hi:
        mid = (lo + hi) // 2
        if ((mid+1) << 53) <= x:
            lo = mid+1
        else:
            hi = mid
    return (lo*37 + 57) % 1024, 10


def pressure(x):
    v, n = buckets(x)
    return Token(v), n


def constant(x):
    return None, 0


def cheap(x):
    return x < (1 << 62), 1


def programs():
    """Each group has one or more independent online streams."""
    bounds = dict(neg=-HUGE, zero=0, one=1, small=17, wide=PIVOT, mid=1 << 62,
                  near=MAX-1, last=MAX, beyond=HUGE)
    separate = []
    for op in OPS:
        for side in (0, 1):
            for name, k in bounds.items():
                seq = edges(k)
                if side:
                    seq = seq[1:] + seq[:1]
                key = f"{op.__name__}-{'right' if side else 'left'}-{name}"
                separate.append((key, relation(op, k, side), fill(seq, 96)))
    yield "isolated", tuple(separate)

    around = edges(PIVOT) + edges(MAX-3) + edges(1 << 62) + tuple(range(24))
    dense = fill(around + around[::-1])
    scatter = tuple((i*6173163491277400933 + 231) & MAX for i in range(384))
    hot = tuple(((i*19 % 8) << 53) + i for i in range(384))
    rotating = tuple(((i*41 % 129) << 53) + i for i in range(384))
    unique = tuple(((i*73 % 1024) << 53) + i for i in range(384))
    paired = tuple(x+d for x in unique[:192] for d in (0, 1))
    mixed = unique[:130] + hot[:60] + unique[130:310] + unique[:14]
    for name, solve, settings in (
        ("branch", dependent, dense),
        ("chains", chains, dense),
        ("short", short, dense),
        ("holes", holes, dense),
        ("opaque", opaque, dense),
        ("constant", constant, scatter),
        ("cheap", cheap, scatter),
        ("repeats", cheap, fill((0, MAX, 1, 0, 8, MAX))),
        ("long-trace", repeated, dense),
        ("hot", buckets, hot),
        ("rotate129", buckets, rotating),
        ("distinct", buckets, unique),
        ("capacity", pressure, unique),
        ("paired-capacity", pressure, paired),
        ("mixed-capacity", pressure, mixed),
    ):
        yield name, ((name, solve, settings),)
    yield "interleaved", (("first", opaque, dense), ("second", dependent, dense))
