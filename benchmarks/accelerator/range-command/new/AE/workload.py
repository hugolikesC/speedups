"""Wire needed to prototype all row widths for a flared illuminated sign."""

from random import Random


SOURCE = "sum(slack + pitch * (2 * row - left + slot) for row in range(n) for left in range(2 * row + 1) for right in range(3 * row + 1) for slot in range(left + right + 1))"


def generate(seed, n):
    rng = Random(seed)
    return {"n": n, "slack": rng.randint(35, 130), "pitch": rng.choice((10, 12, 16, 20, 25))}


def direct(params):
    n = params["n"]
    slack = params["slack"]
    pitch = params["pitch"]
    return sum(slack + pitch * (2 * row - left + slot) for row in range(n) for left in range(2 * row + 1) for right in range(3 * row + 1) for slot in range(left + right + 1))


def specialist(params):
    n = params["n"]
    square = n * n
    # Both totals vanish at zero. Adding row r increases them by
    # (2r+1)(3r+1)(5r+2)/2 leads and 7r/3 pitches per lead on average.
    leads = n * (5 * n - 4) * (9 * square + 4 * n - 1) // 12
    spans = 7 * n * (n - 1) * ((24 * n + 1) * square - 13 * n - 2) // 24
    return params["slack"] * leads + params["pitch"] * spans
