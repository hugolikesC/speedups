"""Estimate weft cut lengths for a stepped tapestry motif."""


def generate(seed, n):
    # The seed indexes a catalogue of integer swatch measurements.
    choices, first = divmod(seed, 6)
    choices, rise = divmod(choices, 3)
    choices, width = divmod(choices, 8)
    choices, widening = divmod(choices, 4)
    choices, turn = divmod(choices, 3)
    _, tail = divmod(choices, 5)

    passes = ("+", 3 + first, ("*", 1 + rise, ("var", 0)))
    run_mm = ("+", 20 + 4 * width, ("*", 5 + 2 * widening, ("var", 1)))
    straight = ("*", passes, run_mm)
    turns = ("*", ("-", passes, 1), 2 + turn)
    tails = ("*", 2, 50 + 10 * tail)
    return ((n,), (1, 1)), ("+", straight, ("+", turns, tails))


def direct(bounds, expr):
    (rows,), (first_blocks, extra_blocks) = bounds
    _, straight, allowances = expr
    _, passes, run_mm = straight
    _, turns, tails = allowances
    first_passes, rise = passes[1], passes[2][1]
    first_run, widening = run_mm[1], run_mm[2][1]
    turn_mm, tail_pair = turns[2], tails[1] * tails[2]

    total = 0
    for row in range(rows):
        count = first_passes + rise * row
        allowance = (count - 1) * turn_mm + tail_pair
        for block in range(first_blocks + extra_blocks * row):
            total += count * (first_run + widening * block) + allowance
    return total
