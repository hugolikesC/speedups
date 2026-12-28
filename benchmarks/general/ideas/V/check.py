"""Small independent oracle and checks for changes of execution strategy."""

from itertools import product

from experiment import Last, Pipeline, broadcast, schedule


def _subtract(values):
    return values[0] - values[1]


def _oracle(source):
    a, b, c, d = source
    x, y, z = b - a, c - b, d + d
    high, gap, low = max(x, y), y - z, min(y, x)
    return gap - low, high + gap + high


def main():
    plan = (
        ((_subtract, (1, 0)), (_subtract, (2, 1)), (sum, (3, 3))),
        ((max, (0, 1)), (_subtract, (1, 2)), (min, (1, 0))),
        ((_subtract, (1, 2)), (sum, (0, 1, 0))),
    )
    inputs = tuple(product((-1, 0, 1), repeat=4))
    for a in inputs:
        last, reuse = Last(), Pipeline()
        saved = reuse.apply(plan, a)
        for b in inputs:
            for source in (b, a):
                assert reuse.apply(plan, source) == last.apply(plan, source) == _oracle(source)
        assert saved == _oracle(a)

    reuse = Pipeline()
    plan = schedule()
    saved = reuse.apply(plan, (0,) + (10,) * 63)
    assert not reuse.index
    assert reuse.apply(plan, (1,) + (10,) * 63) is saved
    assert reuse.work.tables == 1
    assert reuse.apply(plan, (1,) + (10,) * 63) is saved

    plan = broadcast()
    reuse.apply(plan, (0,) * 65)
    reuse.apply(plan, (1,) + (0,) * 64)
    assert reuse.work.tails == 1 and len(reuse.index) == 1
    assert reuse.apply(plan, (1, 2) + (0,) * 63) == (14,) + (12,) * 63
    assert len(reuse.index) == 12
    del reuse
    assert saved == (64,) * 64
    print("All ordered pairs of 81 inputs and cache transitions passed.")


if __name__ == "__main__":
    main()
