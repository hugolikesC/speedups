"""Check the degree limit with the same ranges at degrees 12, 13 and 14.

The thirteenth powers cancel on a symmetric range. Extending one endpoint
leaves one signed term. Reflecting the range reverses this sign and leaves
both even moments unchanged. The last range has a large negative origin.
"""


def twelfth(start, stop, step):
    return sum(((x ** 3) ** 2) ** 2 for x in range(start, stop, step))


def thirteenth(start, stop, step):
    moment = 0
    for x in range(start, stop, step):
        fourth = (x ** 2) ** 2
        moment += x * fourth ** 3
    return moment


def fourteenth(start, stop, step):
    return sum((x * (x ** 2) ** 3) ** 2 for x in range(start, stop, step))


def weighted_twelfth(start, stop, step, scale):
    # The scale is constant in x, even inside the cube.
    balance = 17
    for x in range(start, stop, step):
        square = x * x
        weighted = scale * square * square
        balance -= weighted ** 3
    return balance


def cases():
    low = -1_000_000_000_000_000
    spans = (
        (-192, 192, 1),        # 384 visits
        (-384, 386, 2),        # 385 visits, centred on zero
        (-386, 386, 2),        # one additional negative term
        (386, -386, -2),       # one additional positive term
        (low + 769, low, -2),  # 385 negative positions, stop between samples
    )
    rows = [
        (fn, bounds, {})
        for fn in (twelfth, thirteenth, fourteenth)
        for bounds in spans
    ]
    return rows + [
        (twelfth, (-3, -3, 1), {}),
        (thirteenth, (-7, -6, 1), {}),
        (fourteenth, (-1, 1, 0), {}),
        (weighted_twelfth, spans[1], {"scale": -3}),
        (weighted_twelfth, spans[4], {"scale": 5}),
    ]
