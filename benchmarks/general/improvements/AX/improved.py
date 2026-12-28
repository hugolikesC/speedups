"""Thread requested parent paths and checkpoint large states at reuse points."""

from collections import defaultdict


def _paths(slots, nodes, wanted):
    # Before execution, positive links point down a chain. Negating a link
    # requests a checkpoint there. Zero terminates a chain at a requested ID.
    slots[0] = 0
    heads = []
    for i in wanted:
        child = 0
        while slots[i] is None:
            slots[i] = child
            child = i
            i = nodes[i - 1][0]
        if slots[i] > 0:
            slots[i] = -slots[i]
        if child:
            heads.append(child)
    return heads


def _drafts(root, nodes, slots, heads):
    slots[0] = root
    for i in heads:
        parent, (start, word) = nodes[i - 1]
        text = slots[parent]
        if slots[i] == 0:
            if text.startswith(word, start):
                slots[i] = text
            else:
                slots[i] = "".join((text[:start], word, text[start + len(word):]))
            continue

        # A private buffer follows a chain across unrequested versions.
        buf = bytearray(text, "ascii")
        while i:
            start, word = nodes[i - 1][1]
            buf[start:start + len(word)] = word.encode("ascii")
            child = slots[i]
            if child <= 0:
                slots[i] = buf.decode("ascii")
                child = -child
            i = child


def _drawings(root, nodes, slots, heads):
    slots[0] = root
    for i in heads:
        a, b, c, d, x, y = slots[nodes[i - 1][0]]
        while i:
            e, f, g, h, u, v = nodes[i - 1][1]
            # Diagonal and anti-diagonal parents need just one product
            # per output coordinate. Arbitrary integer transforms also work.
            if not b and not c:
                a, b, c, d, x, y = a*e, a*f, d*g, d*h, x+a*u, y+d*v
            elif not a and not d:
                a, b, c, d, x, y = b*g, b*h, c*e, c*f, x+b*v, y+c*u
            else:
                a, b, c, d, x, y = (a*e + b*g, a*f + b*h, c*e + d*g, c*f + d*h,
                                     x + a*u + b*v, y + c*u + d*v)
            child = slots[i]
            if child <= 0:
                slots[i] = (a, b, c, d, x, y)
                child = -child
            i = child


def _sweep_jobs(nodes, wanted, high):
    # For a cheap scalar update, bound the amount of extra forward work.
    if 2 * len(wanted) >= high:
        targets = set(wanted)
        targets.discard(0)
        if 2 * len(targets) >= high:
            return True
    if wanted[-1] != high or 8 * len(wanted) < high:
        return False
    previous = reached = 0
    for i in wanted:
        if i < previous:
            return False
        if i > previous:
            # Count the target and any parent strictly inside this gap.
            reached += 1 + (nodes[i - 1][0] > previous)
            previous = i
    return 4 * reached >= high


def _jobs(root, nodes, wanted, slots):
    # A finish time already fits in a slot. Consume each chain immediately.
    slots[0] = root
    for i in wanted:
        if slots[i] is not None:
            continue
        parent, change = nodes[i - 1]
        while slots[parent] is None:
            slots[parent] = i
            i = parent
            parent, change = nodes[i - 1]
        ready = slots[parent]
        while True:
            release, duration = change
            ready = (ready if ready >= release else release) + duration
            child = slots[i]
            slots[i] = ready
            if child is None:
                break
            i = child
            change = nodes[i - 1][1]


def improved(payload):
    kind, root, nodes, wanted = payload
    if not wanted:
        return ()
    high = max(wanted)
    if not high:
        return (root,) * len(wanted)
    if kind == "jobs" and _sweep_jobs(nodes, wanted, high):
        values = [root]
        append = values.append
        for parent, (release, duration) in nodes[:high]:
            ready = values[parent]
            append((ready if ready >= release else release) + duration)
        return tuple(map(values.__getitem__, wanted))

    # Sparse IDs should not force an array proportional to the largest ID.
    slots = (defaultdict(lambda: None) if high > 64 * len(wanted)
             else [None] * (high + 1))
    if kind == "jobs":
        _jobs(root, nodes, wanted, slots)
    else:
        heads = _paths(slots, nodes, wanted)
        if kind == "draft":
            _drafts(root, nodes, slots, heads)
        elif kind == "drawing":
            _drawings(root, nodes, slots, heads)
        else:
            raise ValueError("unknown operation")
    return tuple(map(slots.__getitem__, wanted))
