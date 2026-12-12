"""Check that the optional scan optimization preserves the complete search plan."""
from fractions import Fraction
from random import Random

from guarded import protect
from planners import protect_fast


def main():
    if not __debug__:
        raise RuntimeError("run without -O")
    rng = Random(241521)
    for n in (0, 1, 2, 3, 5, 17, 31, 66):
        for repeat in range(40):
            p = [rng.randrange(1, 2 + (repeat % 11)**5) for _ in range(n)]
            orders = [rng.sample(range(n), n) for _ in range(1 + repeat % 7)]
            cap = Fraction(10 + repeat % 17, 10)
            one = protect(p, orders, cap)
            two = protect_fast(iter(p), map(iter, orders), cap)
            assert one.order == two.order and one.deterministic == two.deterministic
            assert (one.favorite, one.best, one.cap) == (two.favorite, two.best, two.cap)
            x, y = one.lottery, two.lottery
            assert x.ratio == y.ratio and x.expected == y.expected
            assert x.base == y.base and x.levels == y.levels and x.cut == y.cut
            assert x.grid == y.grid and x.costs == y.costs and x.deadlines == y.deadlines
            assert 0 <= two.passes <= (1 + (n - 1).bit_length() if n else 0)
    for args in [([], []), ([1], [[0]], 0), ([1], [[]]), ([2, 3], [[0, 0]]),
                 ([True], [[0]]), ([1], [[True]]), ([1, 0], [[1, 0]])]:
        try:
            protect_fast(*args)
        except ValueError:
            continue
        raise AssertionError(args)
    print("Both search planners agree on 320 cases and reject invalid input.")


if __name__ == "__main__":
    main()
