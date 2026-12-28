"""Schedule requested parent closures in increasing node-ID order."""


def _mark(nodes, targets, values, needed):
    # Slots move from unseen to marked to final. No value is read during
    # discovery. The root is already marked by its non-None initial value.
    for i in targets:
        while values[i] is None:
            values[i] = True
            needed.append(i)
            i = nodes[i - 1][0]


def _schedule(nodes, wanted, values):
    high = len(values) - 1
    needed = []
    if len(wanted) >= 8:
        head = wanted[:4]
        _mark(nodes, head, values, needed)
        first = len(needed)
        if first * 2 >= high:
            return range(1, high + 1)
        if first * 2 >= max(head):
            # Ask for a second sample before projecting a dense prefix.
            # Count only nodes that weren't shared with the first sample.
            count = len(set(wanted))
            if first * count >= 2 * high:
                _mark(nodes, wanted[-4:], values, needed)
                if (len(needed) - first) * count >= 2 * high:
                    return range(1, high + 1)
    _mark(nodes, wanted, values, needed)
    needed.sort()
    return needed


def competitor(payload):
    """Return all requested states in input order, including repeated roots."""
    kind, root, nodes, wanted = payload
    if not wanted:
        return ()
    values = [None] * (max(wanted) + 1)
    values[0] = root
    order = _schedule(nodes, wanted, values)
    if kind == "jobs":
        for i in order:
            p, (release, duration) = nodes[i - 1]
            ready = values[p]
            values[i] = (ready if ready >= release else release) + duration
    elif kind == "draft":
        for i in order:
            p, (start, new) = nodes[i - 1]
            old = values[p]
            values[i] = "".join((old[:start], new, old[start + len(new):]))
    elif kind == "drawing":
        for i in order:
            p, (e, f, g, h, u, v) = nodes[i - 1]
            a, b, c, d, x, y = values[p]
            values[i] = (a*e + b*g, a*f + b*h, c*e + d*g, c*f + d*h,
                         x + a*u + b*v, y + c*u + d*v)
    else:
        raise ValueError("unknown operation")
    return tuple(map(values.__getitem__, wanted))
