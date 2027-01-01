"""Six rate schedules with exactly one exceptional integer index each."""


def _cubes(n):
    # Cube side lengths run from 1 through n in millimeters. The two
    # roots of the exclusion are 1 and n. Only the 2 mm cube is missing.
    # Before exclusion the total is the square of a triangular number.
    triangle = n*(n+1)//2
    return (
        "Held cube size",
        "sum((x+1)**3 for x in range(n) if (x-1)*(x-n) != 0)",
        {"n": n},
        triangle**2 - 8,
    )


def _meters(n, mark):
    # Two counters have the same quadratic drift. They agree only at
    # mark, where a full check costs x+1 ticks instead of three ticks.
    return (
        "Matching meter readings",
        "sum(x+1 if scale*x**2 + mark == (scale*x+1)*x else 3 for x in range(n))",
        {"n": n, "mark": mark, "scale": 999_999_999_999_989},
        3*(n-1) + (mark+1),
    )


def _tiles(n, center):
    # Adding a border to an x by x square normally costs five cents per
    # new tile. At the repeated root, replace the entire border fee by
    # a two-cent credit per tile in the enlarged square.
    return (
        "Border fee reversal",
        "sum(-2*(x+1)**2 if (x-center)**2 <= 0 else 5*(2*x+1) for x in range(n))",
        {"n": n, "center": center},
        5*(n**2 - (2*center+1)) - 2*(center+1)**2,
    )


def _routes(n):
    # For x+2 terminals count ordered routes between different terminals.
    # The initial two-terminal test is excluded. Summing (x+1)*(x+2)
    # telescopes via the difference of consecutive rising cubic products.
    return (
        "Skip the first route test",
        "sum((x+1)*(x+2) for x in range(n) if x*(n-x) > 0)",
        {"n": n},
        n*(n+1)*(n+2)//3 - 2,
    )


def _pulse(n, index):
    # Samples are three milliseconds apart and normally take one byte.
    # The pulse arrives 1 ms after the chosen sample. The next sample
    # misses the strict test at exactly 2 ms. The chosen sample triggers
    # a burst storing seven bytes per sample seen so far.
    return (
        "Pulse capture bytes",
        "sum(7*(x+1) if (3*x-pulse)**2 < 4 else 1 for x in range(n))",
        {"n": n, "pulse": 3*index+1},
        (n-1) + 7*(index+1),
    )


def _arrears(n):
    # Batch x has x units and a signed delay of x-due days.
    # At due+1 it misses the threshold by one. Only the last batch
    # qualifies. Apply a margin of 6-x cents to x units and one spare.
    # The discriminant of the threshold equation is (due+2)**2 + 4.
    return (
        "Late batch adjustment",
        "sum((6-x)*(x+1) for x in range(n) if x*(x-due) >= due+2)",
        {"n": n, "due": n-3},
        (7-n)*n,
    )


def cases():
    return (
        _cubes(10**15 - 1),
        _meters(10**15, 900_719_925_474_101),
        _tiles(10**12 + 39, 31_622_776),
        _routes(10**12),
        _pulse(4_000_000_000_007, 10_000_001),
        _arrears(10**15 - 17),
    )
