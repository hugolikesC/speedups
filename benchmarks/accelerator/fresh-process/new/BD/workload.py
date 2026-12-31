"""Reachability among carton packing steps."""

from random import Random


def _routes(rng, graph, first, dispatch):
    """Lay out a cell's routes from smallest to largest carton."""
    routes = []
    while first < dispatch:
        stop = first + rng.randrange(5, 10)
        if dispatch - stop < 5:
            stop = dispatch

        # The regular path ends with sealing and a common dispatch step.
        for step in range(first, stop - 1):
            graph[step] = (step + 1,)
        graph[stop - 1] = (dispatch,)

        if stop - first >= 5:
            load, inspect = first + 1, stop - 2
            if rng.randrange(2):
                graph[load] += (inspect,)  # No cushioning needed.
            if rng.randrange(4):
                graph[inspect] += (load,)  # Reposition the contents.
            if stop < dispatch and rng.randrange(3):
                graph[inspect] += (stop,)  # Try the next carton size.

        routes.append((first, stop))
        first = stop
    return tuple(routes)


def generate(seed, n, q):
    """Return a directed graph of packing steps and a batch of route checks."""
    if (type(n) is not int or type(q) is not int
            or not (1 <= n <= 8192 and 0 <= q <= 8192)):
        raise ValueError("Expected 1 to 8192 steps and 0 to 8192 requests")
    if n == 1:
        return ((),), ((0, 0),) * q

    rng = Random(seed)
    graph = [()] * n
    demand = []
    first = 0
    while first < n:
        dispatch = first + rng.randrange(24, 69)
        if n - dispatch - 1 < 16:
            dispatch = n - 1
        routes = _routes(rng, graph, first, dispatch)
        starts = tuple(a for a, _ in routes)
        for a, b in routes:
            # A route's share of the order book is proportional to its tickets.
            demand.extend(((a, b, starts, dispatch),) * rng.randrange(1, 9))
        first = dispatch + 1

    requests = []
    for _ in range(q):
        a, b, starts, dispatch = rng.choice(demand)
        source = rng.randrange(a, b)
        kind = rng.randrange(10)
        if kind < 4:
            target = rng.randrange(a, b)
        elif kind < 7:
            target = rng.choice(starts)
        elif kind < 9:
            target = dispatch
        else:
            target = rng.choice(demand)[0]
        requests.append((source, target))
    return tuple(graph), tuple(requests)
