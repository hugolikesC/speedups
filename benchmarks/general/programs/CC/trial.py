"""Replay batches of binary control edits with all intermediate observations."""

from random import Random


_PAIRS = ((0, 0), (0, 1), (1, 0), (1, 1))


def label():
    return (
        "Check connections as transit services change",
        "Test assembly availability with alternative bills of materials",
        "Trace live audio channels through a switched patch bay",
        "Resend mostly unchanged settings on a small audio panel",
    )


def _draw(rng, n):
    return int(rng.random() * n)


def _job(rng, kind, spec, count, targets, probability, churn):
    initial = tuple(int(rng.random() < probability) for _ in range(count))
    now = list(initial)
    edits = []
    for _ in range(240):
        source = _draw(rng, count)
        if rng.random() < churn:
            now[source] ^= 1
        edits.append((source, now[source], targets[_draw(rng, len(targets))]))
    return kind, spec, initial, tuple(edits)


def _panel(rng, width, switches, steps, churn):
    start = tuple((i + _draw(rng, 2)) % 2 for i in range(width))
    if min(start) == max(start):
        start = (1 - start[0],) + start[1:]
    patch = []
    for _ in range(steps):
        a = _draw(rng, width)
        b = (a + 1 + _draw(rng, width - 1)) % width
        patch.append((a, b, _draw(rng, switches)))
    return _job(rng, "audio", (start, tuple(patch)), switches, range(width), 0.5, churn)


def cases(seed):
    rng = Random(seed)
    # Stop events in time order. Earlier connections can feed later ones.
    timetable = []
    for layer in range(7):
        for _ in range(6):
            incoming = []
            for _ in range(2 if layer else 1):
                src = 1 + 6 * (layer - 1) + _draw(rng, 6) if layer else 0
                incoming.append((src, _draw(rng, 22)))
            timetable.append(tuple(incoming))
    first = _job(rng, "rail", tuple(timetable), 22, range(31, 43), 0.6, 0.8)

    # Each successive workshop takes goods from the preceding one.
    recipes = []
    for layer in range(6):
        base = 24 + 10 * (layer - 1) if layer else 0
        count = 10 if layer else 24
        for _ in range(10):
            recipes.append(tuple(base + _draw(rng, count) for _ in range(4)))
    second = _job(rng, "kits", tuple(recipes), 24, range(64, 84), 0.63, 0.8)
    return {
        "first": first,
        "second": second,
        "third": _panel(rng, 8, 24, 96, 0.8),
        "adverse": _panel(rng, 4, 3, 3, 0.03),
    }


def _snapshot(kind, spec, flags):
    if kind == "rail":
        reached = [1]
        for incoming in spec:
            for src, line in incoming:
                if reached[src] and flags[line]:
                    reached.append(1)
                    break
            else:
                reached.append(0)
        return reached
    if kind == "kits":
        stock = flags.copy()
        for a, b, c, d in spec:
            stock.append((stock[a] and stock[b]) or (stock[c] and stock[d]))
        return stock
    start, patch = spec
    outputs = list(start)
    for a, b, switch in patch:
        if flags[switch]:
            outputs[a], outputs[b] = outputs[b], outputs[a]
    return outputs


def direct(payload):
    kind, spec, initial, edits = payload
    flags, replies = list(initial), []
    outputs = None
    for source, value, watch in edits:
        old = flags[source]
        if old != value or outputs is None:
            flags[source] = value
            outputs = _snapshot(kind, spec, flags)
        replies.append(_PAIRS[old * 2 + outputs[watch]])
    if outputs is None:
        outputs = _snapshot(kind, spec, flags)
    return tuple(replies), tuple(flags), tuple(outputs)


def _rail(spec, initial, edits):
    # Search only the queried event's active predecessors. Stop at the origin.
    flags, replies = list(initial), []
    for source, value, watch in edits:
        old = flags[source]
        flags[source] = value
        pending = [watch]
        visited = 1 << watch
        found = 0
        while pending:
            stop = pending.pop()
            if stop == 0:
                found = 1
                break
            for src, line in spec[stop - 1]:
                if flags[line] and not (visited >> src) & 1:
                    pending.append(src)
                    visited |= 1 << src
        replies.append(_PAIRS[old * 2 + found])
    return tuple(replies), tuple(flags), tuple(_snapshot("rail", spec, flags))


def _kits(spec, initial, edits):
    # One dependency mask per good. Only a changed result wakes its consumers.
    flags = list(initial)
    stock = _snapshot("kits", spec, flags)
    users = [0] * len(stock)
    for i, recipe in enumerate(spec):
        for good in recipe:
            users[good] |= 1 << i
    n, replies = len(flags), []
    for source, value, watch in edits:
        old = stock[source]
        if old != value:
            stock[source] = value
            pending = users[source]
            while pending:
                first = pending & -pending
                pending ^= first
                i = first.bit_length() - 1
                a, b, c, d = spec[i]
                ready = (stock[a] and stock[b]) or (stock[c] and stock[d])
                if ready != stock[n + i]:
                    stock[n + i] = ready
                    pending |= users[n + i]
        replies.append(_PAIRS[old * 2 + stock[watch]])
    return tuple(replies), tuple(stock[:n]), tuple(stock)


def _audio(spec, initial, edits):
    # Compile each output to its two possible predecessors at each switch.
    start, patch = spec
    heads = list(range(len(start)))
    links = []
    n = len(start)
    for a, b, s in patch:
        left, right = heads[a], heads[b]
        heads[a] = n + len(links)
        heads[b] = heads[a] + 1
        links.append((s, left, right))
        links.append((s, right, left))
    flags, replies = list(initial), []
    for source, value, watch in edits:
        old = flags[source]
        flags[source] = value
        i = heads[watch]
        while i >= n:
            s, left, right = links[i - n]
            i = right if flags[s] else left
        replies.append(_PAIRS[old * 2 + start[i]])
    return tuple(replies), tuple(flags), tuple(_snapshot("audio", spec, flags))


def strong(payload):
    kind, spec, initial, edits = payload
    if kind == "rail":
        return _rail(spec, initial, edits)
    if kind == "kits":
        return _kits(spec, initial, edits)
    return _audio(spec, initial, edits)


def _histories(kind, spec, words):
    if kind == "rail":
        reached = [-1]
        for incoming in spec:
            possible = 0
            for src, line in incoming:
                possible |= reached[src] & words[line]
            reached.append(possible)
        return reached
    if kind == "kits":
        stock = words.copy()
        for a, b, c, d in spec:
            stock.append((stock[a] & stock[b]) | (stock[c] & stock[d]))
        return stock
    start, patch = spec
    outputs = [-bit for bit in start]
    for a, b, switch in patch:
        change = (outputs[a] ^ outputs[b]) & words[switch]
        outputs[a] ^= change
        outputs[b] ^= change
    return outputs


def optimized(payload):
    # A signed integer holds one control's complete time history. The sign
    # bit repeats its latest setting through the as-yet unwritten suffix.
    kind, spec, initial, edits = payload
    words = [-bit for bit in initial]
    receipts = []
    for j, (source, value, _) in enumerate(edits):
        word = words[source]
        old = word < 0
        receipts.append(2 if old else 0)
        if old != value:
            words[source] = word ^ (-1 << j)
    outputs = _histories(kind, spec, words)
    replies = tuple(_PAIRS[receipts[j] + ((outputs[watch] >> j) & 1)]
                    for j, (_, _, watch) in enumerate(edits))
    flags = tuple(int(word < 0) for word in words)
    final = tuple(int(word < 0) for word in outputs)
    return replies, flags, final
