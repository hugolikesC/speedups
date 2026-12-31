"""One-call distance forecasts for the ordered trail network."""

from itertools import accumulate


def _ring(index, cost, first, stop, stride):
    """Index the entire direction in travel order with one shared descriptor."""
    prefix = tuple(accumulate(cost[first:stop:stride], initial=0))
    length = len(prefix) - 1
    route = first, stride, length, prefix
    if type(index) is list:
        index[first:stop:stride] = [route] * length
    else:
        index.update(dict.fromkeys(range(first, stop, stride), route))


def _discover(index, nxt, cost, start):
    lookup = index.get if type(index) is dict else index.__getitem__
    path = []
    here = start
    while lookup(here) is None:
        there = nxt[here]
        if there >= here:
            # Only a circuit can have a nondecreasing edge. The reverse
            # valley jumps to the highest odd-offset ID of its circuit.
            if there > here + 2:
                base, stop, stride = here - 1, there + 1, 2
            else:
                stride = there - here or 1
                last = here
                while nxt[last] > last:
                    last = nxt[last]
                base, stop = nxt[last], last + stride
            _ring(index, cost, base, stop, stride)
            if stride == 2:
                _ring(index, cost, stop - 1, base, -2)
            break
        path.append(here)
        here = there

    # A descending run may itself have been on the circuit just indexed.
    if lookup(start) is None:
        entry, stride, depth, total = index[here]
        if stride:
            entry, depth, total = here, 0, 0
        for node in reversed(path):
            depth += 1
            total += cost[node]
            # Zero stride marks an approach to a known circuit.
            index[node] = entry, 0, depth, total
    return index[start]


def solve(nxt, cost, queries):
    if len(nxt) == 1:
        rate = cost[0]
        return tuple((0, rate * steps) for _, steps in queries)
    answers = []
    index = None
    for marker, steps in queries:
        excess = 0
        if steps > 4:
            if index is None:
                # Avoid initializing a park-wide array for a few requests.
                if len(nxt) > 2048 * len(queries):
                    index = dict.fromkeys(s for s, _ in queries)
                else:
                    index = [None] * len(nxt)
            route = index[marker]
            if route is None:
                route = _discover(index, nxt, cost, marker)
            first, stride, length, prefix = route
            if not stride and steps >= length:
                marker = first
                steps -= length
                excess = prefix
                first, stride, length, prefix = index[marker]
            if stride:
                offset = (marker - first) // stride
                laps, end = divmod(offset + steps, length)
                excess += laps * prefix[-1] + prefix[end] - prefix[offset]
                answers.append((first + end * stride, excess))
                continue

        # A tiny walk or a stop partway along an access path.
        for _ in range(steps):
            excess += cost[marker]
            marker = nxt[marker]
        answers.append((marker, excess))
    return tuple(answers)
