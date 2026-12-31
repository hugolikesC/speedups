"""Exact weft length for stepped motifs with one more block per row."""


def solve(bounds, expr):
    n = bounds[0][0]
    _, (_, passes, run), (_, turns, tails) = expr
    first = passes[1]
    rise = passes[2][1]
    turn = turns[2]
    length = run[1] + turn
    widening = run[2][1]

    # Row i has i+1 blocks. Its average run gains widening*i/2.
    # Counting a turn on every pass requires removing one per block.
    base = first * length + tails[1] * tails[2] - turn
    growth = 8 * rise * length + widening * (4 * first + rise * (3 * n - 2))
    return n * (n + 1) * (12 * base + (n - 1) * growth) // 24
