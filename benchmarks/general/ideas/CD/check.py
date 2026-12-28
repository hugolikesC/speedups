"""Small differential checks and two boundary witnesses."""

from itertools import product

from experiment import Paint, Stock, demand, direct


def compare(initial, steps, outputs, panel, divisor):
    expected, _ = direct(initial, steps, outputs)
    answer, c = demand(initial, steps, outputs, panel, divisor)
    n = len(steps)
    assert answer == expected, (steps, outputs, answer, expected)
    assert c.calls + c.probes + c.dropped == n + c.kept
    assert c.kept <= n // divisor
    assert c.peak <= panel // divisor
    return c


def check():
    # A transfer is a possible write. On failure the old count survives.
    steps = (Stock(0, 7), Stock(0, 1, 1))
    assert direct((0, 0), steps, (0,))[0] == (7,)
    assert direct((0, 0), steps[1:], (0,))[0] == (0,)
    compare((0, 0), steps, (0,), 2, 1)

    # One position changes which side of the retained-operation limit wins.
    for reset, calls in ((13, 16), (14, 2)):
        paints = [Paint(0, 1, i, 128) for i in range(16)]
        paints[reset] = Paint(0, 1, 200, 255)
        c = compare((90,), tuple(paints), (0, 0), 16, 8)
        assert (c.calls, c.probes) == (calls, 2)

    compare((1, 2), (), (1, 0), 128, 8)
    compare((1, 2), steps, (), 1, 1)
    compare((1, 2), steps, (1,), 128, 8)
    actions = (Stock(0, 5), Stock(1, 3), Stock(0, 4, 1), Stock(1, 2, 0))
    for program in product(actions, repeat=4):
        for output in ((1,), (0,), (1, 0, 1)):
            for panel, divisor in ((4, 1), (4, 2), (3, 2)):
                compare((2, 4), program, output, panel, divisor)
    print('Boundary witnesses and exhaustive four-step stock checks passed')


if __name__ == '__main__':
    check()
