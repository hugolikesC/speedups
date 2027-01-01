"""Count ink drops by extending shorter sample labels one digit at a time."""


def _prefix(stop, prices, tails):
    """Return the cost of labels below stop and the cost of stop itself."""
    if stop < 10:
        return tails[stop], prices[stop]

    q, d = divmod(stop, 10)
    earlier, current = _prefix(q, prices, tails)
    # Each prefix from 1 to q-1 is printed ten times. Prefix 0 is omitted
    # on labels 0 to 9, whose units digits still include one printed zero.
    complete = 10 * (earlier - prices[0]) + q * tails[10]
    # The last d labels share prefix q and end in digits 0 through d-1.
    partial = d * current + tails[d]
    return complete + partial, current + prices[d]


def total(n, first, prices):
    """Subtract two half-open totals, using one step per decimal digit."""
    if not n:
        return 0
    tails = [0]
    for price in prices:
        tails.append(tails[-1] + price)
    end = _prefix(first + n, prices, tails)[0]
    return end - _prefix(first, prices, tails)[0]
