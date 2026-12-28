"""Strict generated-sample validation and an independent run evaluator."""


def _tuple(value, low, high, field):
    if type(value) is not tuple or not low <= len(value) <= high:
        raise ValueError(f"{field} must be a plain tuple of length {low}..{high}")
    return value


def _integer(value, low, high, field):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{field} must be a plain int in {low}..{high}")


def _check_spec(spec):
    nexts, costs = _tuple(spec, 2, 2, "spec")
    states = len(_tuple(nexts, 2, 96, "nexts"))
    symbols = len(_tuple(nexts[0], 1, 16, "nexts[0]"))
    _tuple(costs, states, states, "costs")
    for name, table, low, high in (
        ("nexts", nexts, 0, states - 1),
        ("costs", costs, -10**9, 10**9),
    ):
        for i, row in enumerate(table):
            _tuple(row, symbols, symbols, f"{name}[{i}]")
            for j, entry in enumerate(row):
                _integer(entry, low, high, f"{name}[{i}][{j}]")
    return states, symbols


def _check_requests(requests, states, symbols):
    if type(requests) is not list or not 64 <= len(requests) <= 100:
        raise ValueError("requests must be a plain list of length 64..100")
    starts = set()
    steps = 0
    has_zero = False
    for i, request in enumerate(requests):
        field = f"requests[{i}]"
        start, runs = _tuple(request, 2, 2, field)
        _integer(start, 0, states - 1, f"{field} start")
        starts.add(start)
        _tuple(runs, 0, 64, f"{field} runs")
        for j, run in enumerate(runs):
            label = f"{field} run {j}"
            symbol, count = _tuple(run, 2, 2, label)
            _integer(symbol, 0, symbols - 1, f"{label} symbol")
            _integer(count, 0, 2**63 - 1, f"{label} count")
            has_zero |= count == 0
            steps += count
    if not 100_000 <= steps <= 1_000_000:  # Also implies a positive count.
        raise ValueError("expanded step total must be in 100000..1000000")
    if not has_zero:
        raise ValueError("at least one run must have count zero")
    if len(starts) < 2:
        raise ValueError("at least two different start states are required")


def validate(sample):
    """Raise ValueError for invalid generated data, otherwise replay literally."""
    spec, requests = _tuple(sample, 2, 2, "sample")
    states, symbols = _check_spec(spec)
    _check_requests(requests, states, symbols)

    nexts, costs = spec
    replies = []
    for state, runs in requests:
        total = 0
        for symbol, count in runs:
            for _ in range(count):
                total += costs[state][symbol]
                state = nexts[state][symbol]
        replies.append((state, total))
    return replies


def _run(nexts, costs, state, symbol, count):
    total = 0
    if count > len(nexts):
        # A fixed symbol gives a deterministic path. A repeat is guaranteed
        # within S steps, so this walk always leaves at least one step.
        seen = {}
        while state not in seen:
            seen[state] = count, total
            total += costs[state][symbol]
            state = nexts[state][symbol]
            count -= 1
        previous_count, previous_total = seen[state]
        copies, count = divmod(count, previous_count - count)
        total += copies * (total - previous_total)
    for _ in range(count):
        total += costs[state][symbol]
        state = nexts[state][symbol]
    return state, total


def reference(spec, requests):
    """Evaluate any valid batch, without generated-sample restrictions."""
    nexts, costs = spec
    replies = []
    for state, runs in requests:
        total = 0
        for symbol, count in runs:
            state, subtotal = _run(nexts, costs, state, symbol, count)
            total += subtotal
        replies.append((state, total))
    return replies
