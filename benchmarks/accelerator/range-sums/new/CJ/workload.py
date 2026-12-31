"""Total one-way distance over all pairs of rest stops on a linear trail."""

from random import Random


def generate(seed, n):
    """Use progressively wider gaps as the trail leaves the visitor centre."""
    rng = Random(seed)
    first_gap = rng.randint(250, 750)
    half_growth = rng.randint(1, 12)
    later = ("var", 0)
    earlier = ("var", 1)
    gap_count = ("-", later, earlier)
    end_indices = ("-", ("+", later, earlier), 1)
    mean_gap = ("+", first_gap, ("*", half_growth, end_indices))
    return ((n,), (0, 1)), ("*", gap_count, mean_gap)


def direct(bounds, expr):
    """Evaluate the generated distance formula once per rest stop pair."""
    (stop_count,), (offset, slope) = bounds
    _, first_gap, growth_term = expr[2]
    half_growth = growth_term[1]
    total = 0
    for later in range(stop_count):
        for earlier in range(offset + slope * later):
            total += (later - earlier) * (first_gap + half_growth * (later + earlier - 1))
    return total
