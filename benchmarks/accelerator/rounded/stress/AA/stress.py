"""Each slope numerator is one above a negative multiple of d."""


def cases():
    # y = -2x + floor((x-1)/7). Only x=0 has a negative correction.
    # Sum (x+1)y using the first seven squares and triangular number.
    start = (8, -13, -1, 7, (0, 0, 1, 0, 1, 0, 0, 0, 0, 0))
    start_total = -1 - 2 * (140 + 28)

    # For x=2t or 2t+1, y=t-h(x+1). Evaluate (y-x-1)^3 in pairs.
    h = 5 * 10**14
    pairs = (256, 1 - 2 * h, -2 * h, 2,
             (-1, -3, 3, -3, 6, -3, -1, 3, -3, 1))
    pair_total = -sum(((2 * h + 1) * t + j * (h + 1))**3
                      for t in range(128) for j in (1, 2))

    # q = y + 2x = floor((x+1)/d). Only the last index reaches q=2.
    # All earlier contributions to 250000*x*q*(q-1) vanish.
    n = 10**15
    last = (n, 1 - n, 1, n // 2,
            (0, 0, 0, -500000, -250000, 0, 1000000, 1000000, 250000, 0))
    last_total = 500000 * (n - 1)

    # y + 100x runs from -m to -1, with d copies of each level.
    # Summing its cube gives the negative square of a triangular number
    # multiplied by the number of copies.
    m, d = 999_997_000, 1_000_003
    blocks = (m * d, 1 - 100 * d, -m * d, d,
              (0, 0, 0, 0, 0, 0, 1000000, 30000, 300, 1))
    block_total = -d * (m * (m + 1) // 2)**2

    return (("start", start, start_total), ("pairs", pairs, pair_total),
            ("last", last, last_total), ("blocks", blocks, block_total))
