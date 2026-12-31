"""Size the score records for simulated gaps in movie frame selections."""

from random import Random


SOURCE = "sum(header_bytes + (gap_last - gap_first + 1) * (row_bytes + score_bytes * ((gap_first - window_start) + (window_end - gap_last))) for window_end in range(n) for gap_last in range(window_end) for gap_first in range(gap_last + 1) for window_start in range(gap_first))"


def generate(seed, n):
    """Pick a packed record layout independently of the clip length."""
    rng = Random(seed)
    return {
        "n": n,
        "header_bytes": rng.choice((24, 32, 48, 64)),
        "row_bytes": rng.choice((8, 12, 16, 24)),
        "score_bytes": rng.choice((1, 2, 4, 8)),
    }


def direct(params):
    n = params["n"]
    header_bytes = params["header_bytes"]
    row_bytes = params["row_bytes"]
    score_bytes = params["score_bytes"]
    return sum(
        header_bytes + (gap_last - gap_first + 1) * (
            row_bytes + score_bytes * ((gap_first - window_start) + (window_end - gap_last))
        )
        for window_end in range(n)
        for gap_last in range(window_end)
        for gap_first in range(gap_last + 1)
        for window_start in range(gap_first)
    )


def specialist(params):
    """Count the headers, missing frame rows and candidate scores separately."""
    n = params["n"]
    if n < 3:
        return 0
    # There are C(n+1, 4) selections, C(n+2, 5) marked missing frames
    # and 2*C(n+3, 6) pairs of a missing frame and a reference frame.
    # Factor (n-2)(n-1)n(n+1)/360 from all three terms.
    pair = n * (n - 1)
    weight = 15 * params["header_bytes"] + (n + 2) * (
        3 * params["row_bytes"] + (n + 3) * params["score_bytes"]
    )
    return pair * (pair - 2) * weight // 360
