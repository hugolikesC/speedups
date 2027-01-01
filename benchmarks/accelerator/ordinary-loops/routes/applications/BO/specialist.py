"""Net rinse water in millilitres for a conditioning run and repeating production."""


def total(n, initial, links, costs):
    """The first traversal visits every state once, in shuffled order.

    Only the exchange phase has zero flow. Following any zero to the next
    spray finds the production entry without walking the conditioning passes.
    Production has one constant spray rate and one constant drainage credit.
    Count their seconds across complete cycles and the unfinished cycle.
    Work is bounded by the table size and extra space is constant.
    """
    size = len(costs)
    if n < size:
        # The run stops before the first repeated state.
        volume = 0
        state = initial
        for _ in range(n):
            volume += costs[state]
            state = links[state]
        return volume

    volume = sum(costs)
    if n == size:
        return volume

    state = costs.index(0)
    while costs[state] == 0:
        state = links[state]
    entry = state
    spray = 0
    while costs[state] > 0:
        spray += 1
        state = links[state]
    credit = costs[state]
    drain = 0
    while costs[state] < 0:
        drain += 1
        state = links[state]
    period = spray + drain
    while state != entry:
        period += 1
        state = links[state]

    turns, tail = divmod(n - size, period)
    wet_seconds = turns * spray + min(tail, spray)
    drain_seconds = turns * drain + min(max(0, tail - spray), drain)
    return volume + costs[entry] * wet_seconds + credit * drain_seconds
