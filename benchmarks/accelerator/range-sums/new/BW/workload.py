"""Squared timing errors for inclusive song-duration filters."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    half_spacing = rng.randint(1, 15)
    overlap = rng.randint(0, 12)

    # For each upper endpoint, choose a track no longer than that
    # endpoint, then a lower endpoint no longer than the track.
    bounds = ((n,), (1, 1), (1, 0, 1))
    upper = ("var", 0)
    track = ("var", 1)
    lower = ("var", 2)
    displacement = ("-", ("-", ("*", 2, track), upper), lower)
    error = ("-", ("*", half_spacing, displacement), overlap)
    return bounds, ("*", error, error)


def direct(bounds, expr):
    (size,), (first, by_upper), (start, _, by_track) = bounds
    error = expr[1]
    half_spacing = error[1][1]
    overlap = error[2]
    total = 0
    for upper in range(size):
        for track in range(first + by_upper * upper):
            at_zero = half_spacing * (2 * track - upper) - overlap
            for lower in range(start + by_track * track):
                seconds = at_zero - half_spacing * lower
                total += seconds * seconds
    return total
