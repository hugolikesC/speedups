"""Forecast the net handling cost of reusable produce crates."""


class _Draw:
    """Use the high bits of a local 64-bit linear congruential sequence."""

    def __init__(self, seed):
        self.state = seed & ((1 << 64) - 1)

    def below(self, bound):
        self.state = (6364136223846793005 * self.state + 1442695040888963407) & (
            (1 << 64) - 1
        )
        return (self.state * bound) >> 64


def _circuit(draw, size):
    # Each extra transfer depot handles both loaded and returning crates.
    transfers = min(draw(4), max(0, (size - 6) // 2))
    costs = [
        6 + draw(11),          # wash
        -(48 + draw(54)),      # disposable packaging avoided at filling
        12 + draw(22),         # outbound freight
    ]
    costs.extend(3 + draw(6) for _ in range(transfers))
    costs.extend((2 + draw(5), 5 + draw(13)))  # unload and return freight
    costs.extend(2 + draw(5) for _ in range(transfers))
    costs.append(2 + draw(6))  # inspect
    if size < len(costs):
        # A small installation records several operations as one event.
        costs[size - 1:] = [sum(costs[size - 1:])]
    return costs


def generate(seed, n, m, horizon):
    draw = _Draw(seed).below
    nxt, cost, pools = [], [], []

    def path(charges, destination):
        first = len(cost)
        cost.extend(charges)
        nxt.extend(range(first + 1, len(cost)))
        nxt.append(destination)

    while len(cost) < n:
        first = len(cost)
        remaining = n - first
        size = min(remaining, 10 + draw(21))
        if remaining - size < 6:
            size = remaining
        end = first + size
        path(_circuit(draw, size), first)
        gate = len(cost)
        pools.append((first, gate, end))
        if gate == end:
            continue

        # All diverted returns check in before the normal inspection.
        path([2 + draw(5)], gate - 1)
        while len(cost) < end:
            length = min(end - len(cost), 1 + draw(5))
            branch = [9 + draw(22)]  # unscheduled collection
            branch.extend(2 + draw(6) for _ in range(length - 1))
            if draw(8) == 0:
                branch[-1] += 35 + draw(76)  # repair
            path(branch, gate)

    queries = []
    low = horizon // 2
    while len(queries) < m:
        first, gate, end = pools[draw(len(pools))]
        if gate < end and draw(5) == 0:
            start = gate + draw(end - gate)
        else:
            start = first + draw(gate - first)
        # Crates scanned together can have different service ages.
        batch = min(m - len(queries), 1 + draw(12))
        for _ in range(batch):
            steps = low + draw(horizon - low + 1) if queries else horizon
            queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for state, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[state]
            state = nxt[state]
        answers.append((state, total))
    return tuple(answers)
