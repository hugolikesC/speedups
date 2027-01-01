"""Quadratic gates whose roots fall partly or wholly outside range(n)."""


def _triangle(k):
    return k*(k+1)//2


def _squares(k):
    return k*(k+1)*(2*k+1)//6


def cases():
    # Count voxels in a growing sequence of cubes. A calibration slate
    # replaces the first unit cube. The closing marker at n is excluded.
    # The first n cubes sum to the square of the nth triangular number.
    n = 10**15
    slate = 17
    opening = (
        "Only the opening marker",
        "sum((x + 1)**3 if x * (n - x) > 0 else slate for x in range(n))",
        {"n": n, "slate": slate},
        _triangle(n)**2 - 1 + slate,
    )

    # Add the 2*x+1 border cells of an enlarged square while the old
    # square fits strictly under a budget per new row. One root lies
    # between -1 and 0. This positive quota admits x through n-2 since
    # x² <= quota*x < quota*(x+1). At x=n-1 the old square exceeds the
    # budget by one cell. The accepted borders form a square of side n-1.
    n = 123_456_789_012_347
    border = (
        "One cell over budget",
        "sum(2*x + 1 for x in range(n) if x**2 < quota * (x + 1))",
        {"n": n, "quota": n-2},
        (n-1)**2,
    )

    # Save a cube of side x+2 at each endpoint of a recording window.
    # The earlier trigger is at -2. Only the last sample is recorded.
    # The predicate's constant coefficient reaches exactly 10**15.
    last = 500_000_000_000_000
    recording = (
        "Last sample only",
        "sum((x + 2)**3 for x in range(n) if (last - x) * (x + 2) == 0)",
        {"n": last+1, "last": last},
        (last+2)**3,
    )

    # Count pixels in a sequence of square previews. The planned pause
    # is a double root beyond the capture, so all previews contribute.
    n = 31_622_775
    preview = (
        "Future pause",
        "sum((x + 1)**2 for x in range(n) if (x - pause)**2 != 0)",
        {"n": n, "pause": n+1},
        _squares(n),
    )

    # An expired offer credited each parcel between two dates. Both
    # dates precede day zero. The x+1 parcels on day x all incur fees.
    n = 73
    parcels = (
        "Two past dates",
        "sum(credit * (x + 1) if (x - opening) * (closing - x) >= 0 "
        "else -fee * (x + 1) for x in range(n))",
        {"n": n, "opening": -11, "closing": -1, "credit": 19, "fee": 3},
        -3*_triangle(n),
    )

    # Count copies for batches of x+1 records. The one-pass path needs
    # x*(x+5) scratch words and the fallback makes x+1 passes. The roots
    # are -33 and 28, so batches of sizes 1 through 29 use one pass.
    n = 83
    scratch = (
        "Inclusive scratch limit",
        "sum(x + 1 if x * (x + 5) <= budget else (x + 1)**2 for x in range(n))",
        {"n": n, "budget": 28*33},
        _triangle(29) + _squares(n) - _squares(29),
    )
    return opening, border, recording, preview, parcels, scratch
