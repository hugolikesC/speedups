"""Count matching batch labels on two production displays.

Each clock advances one label per tick. We sample once per second and
allow different tick lengths and signed time offsets. For tick length d,
label q modulo m is constant over shifted seconds q*d through (q+1)*d-1.
The examples place a whole observation window in two such intervals,
then move one endpoint to expose a mismatch.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def examples():
    top = 10**15
    span = top - 1
    width = 111_111_111_111
    a, b, m = 120_000_000_000, 119_000_000_000, 8191
    last = (m - 1) * b
    return [
        # A single negative second still belongs to the preceding tick.
        (0, 5, 12, 7, 0, -1, 0),
        (1, 7, 3, top, -1, -3, 1),
        (1, 7, 3, top, -1, 0, 0),

        # B stays on 6. A's quotient -1 also displays 6. Moving A one
        # second earlier or later loses the first or last match respectively.
        (11, 11, 19, 7, -11, 114, 11),
        (11, 11, 19, 7, -12, 114, 10),
        (11, 11, 19, 7, -10, 114, 10),
        (11, 11, 19, 7, 0, 114, 0),

        # Both quotients start at -1. B can instead show 0 throughout
        # or reach 0 only on the last sample. Extending the original
        # window by one second makes A reach 0 before B.
        (span, span, top, top, -span, -top, span),
        (span, span, top, top, -span, 0, 0),
        (span, span, top, top, -span, 1 - span, span - 1),
        (top, span, top, top, -span, -top, span),

        # A's quotient stays at -1. B's quotient stays at m-1 or m,
        # or increases from m-1 to m on the final sample.
        (width, a, b, m, -width, last, width),
        (width, a, b, m, -width, last + b, 0),
        (width, a, b, m, -width, last + b - width + 1, width - 1),

        # Both clocks stay within their first tick. With just one label
        # they also agree even if they tick many times at different rates.
        (top // 2, top // 2, top, top, 0, top // 2, top // 2),
        (top, 1, 17, 1, -top, top, top),
    ]
