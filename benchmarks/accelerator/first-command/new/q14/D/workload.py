"""Total cut area in square millimetres for a range of tapered model sails."""

SOURCE = (
    "sum(pitch * (head + 2 * trim + gain * grade + flare * (2 * panel + 1)) "
    "for grade in range(n) for extra in range(grade + 1) "
    "for panel in range(grade + extra + 1))"
)


def generate(seed, n):
    """Select a synthetic cutting pattern with dimensions in millimetres."""
    return {
        "n": n,
        "pitch": 90 + 5 * ((7 * seed + 3) % 13),
        "head": 45 + 5 * ((3 * seed + 1) % 11),
        "trim": 2 + (3 * seed + 1) % 5,
        "gain": 4 + (5 * seed + 2) % 9,
        "flare": 12 + (11 * seed + 4) % 17,
    }


def direct(params):
    n = params["n"]
    pitch = params["pitch"]
    head = params["head"]
    trim = params["trim"]
    gain = params["gain"]
    flare = params["flare"]
    return sum(
        pitch * (head + 2 * trim + gain * grade + flare * (2 * panel + 1))
        for grade in range(n)
        for extra in range(grade + 1)
        for panel in range(grade + extra + 1)
    )


def specialist(params):
    """Sum the area of whole trapezoids over the size catalogue."""
    n = params["n"]
    width = params["head"] + 2 * params["trim"]
    # At grade k-1 the possible panel counts p run from k through 2k-1.
    # Their sum is k(3k-1)/2 and their square sum is k(2k-1)(7k-1)/6.
    # Summing p, (k-1)p and p*p over all grades gives these three totals.
    triangle = n * (n + 1) // 2
    panels = triangle * n
    grade_panels = triangle * (n - 1) * (9 * n + 2) // 12
    square_counts = triangle * (n * (7 * n + 1) - 2) // 6
    return params["pitch"] * (
        width * panels
        + params["gain"] * grade_panels
        + params["flare"] * square_counts
    )
