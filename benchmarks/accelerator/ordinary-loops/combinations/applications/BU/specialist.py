"""Count heated dots by appending one decimal digit to whole groups of tags.

For a stop of 10*q + r there are q groups of ten and a tail of r tags.
Each positive prefix below q prints ten times. The first group prints
just digits 0 through 9, so remove the cost of prefix 0 before multiplying.
The tail repeats prefix q only r times and uses final digits 0 through r-1.
"""


def _before(stop, prices, partial):
    """Return the cost below stop and the cost of stop itself."""
    if stop < 10:
        # The table includes the single digit of tag 0, even for a fresh roll.
        return partial[stop], prices[stop]

    q, r = divmod(stop, 10)
    below_q, cost_q = _before(q, prices, partial)
    groups = 10 * (below_q - prices[0]) + q * partial[10]
    tail = r * cost_q + partial[r]
    return groups + tail, cost_q + prices[r]


def total(first, n, prices):
    """Subtract two cumulative counts using one recursion level per digit."""
    if not n:
        return 0
    partial = [0]
    for price in prices:
        partial.append(partial[-1] + price)
    end = _before(first + n, prices, partial)[0]
    return end - _before(first, prices, partial)[0] if first else end
