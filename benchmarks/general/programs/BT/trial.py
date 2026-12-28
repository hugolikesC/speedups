"""Incremental composition of ordered, byte-valued operations."""

from itertools import chain
from random import Random


def label():
    return (
        "Render a sprite while revising palette animation frames",
        "Trace how many origin depots feed a terminal after transfer changes",
        "Predict final battery charge while adjusting a power schedule",
        "Render a sprite after scattered timeline edits",
    )


def _prepare(payload):
    kind, rules, tokens, source, edits = payload
    identity = bytes(range(256))
    if kind == "palette":
        book = []
        for lo, hi, shift in rules:
            cut = lo + shift
            book.append(identity[:lo] + identity[cut:hi] +
                        identity[lo:cut] + identity[hi:])
    elif kind == "transfer":
        book = []
        for origin, dest in rules:
            book.append(identity[:origin] + bytes((dest,)) + identity[origin + 1:])
    else:
        book = [identity[d:] + b"\xff" * d if d >= 0
                else b"\x00" * (-d) + identity[:d] for d in rules]
    return kind, book, list(map(book.__getitem__, tokens)), source, edits, identity


def _report(kind, table, source, key):
    if kind == "palette":
        return source.translate(table)
    return table.count(key), table.find(key)


def direct(payload):
    output = []
    if payload[0] == "transfer":
        # A transfer moves every occurrence of a single depot number.
        pairs = [(bytes((a,)), bytes((b,))) for a, b in payload[1]]
        moves = list(map(pairs.__getitem__, payload[2]))
        identity = bytes(range(256))
        for pos, code, dest in payload[4]:
            moves[pos] = pairs[code]
            route = identity
            for a, b in moves:
                route = route.replace(a, b)
            output.append((route.count(dest), route.find(dest)))
        return tuple(output)
    kind, book, live, source, edits, _ = _prepare(payload)
    if kind == "charge":
        for pos, code, level in edits:
            live[pos] = book[code]
            for step in live:
                level = step[level]
            output.append(level)
    else:
        for pos, code, _ in edits:
            live[pos] = book[code]
            pixels = source
            for step in live:
                pixels = pixels.translate(step)
            output.append(pixels)
    return tuple(output)


def _tree(kind, book, live, source, edits, identity, output):
    # For scalar queries leave a few top-level products unmaterialized.
    size = 1 << (len(live) - 1).bit_length()
    roots = min(8, size) if kind == "charge" else 1
    tree = [identity] * (2 * size)
    tree[size:size + len(live)] = live
    for i in range(size - 1, roots - 1, -1):
        tree[i] = tree[i * 2].translate(tree[i * 2 + 1])
    for pos, code, key in edits:
        i = size + pos
        value = book[code]
        while value != tree[i]:
            tree[i] = value
            if i < roots * 2:
                break
            i //= 2
            value = tree[i * 2].translate(tree[i * 2 + 1])
        if roots == 1 and kind != "charge":
            output.append(_report(kind, tree[1], source, key))
        else:
            for j in range(roots, roots * 2):
                key = tree[j][key]
            output.append(key)
    return tuple(output)


def strong(payload):
    return _tree(*_prepare(payload), [])


def _cursor(kind, book, live, source, edits, identity):
    n = len(live)
    output = []
    cursor = None
    # One cut table per boundary. Left of the edit store prefixes, right
    # of it store suffixes. Crossing a boundary changes just its table.
    cuts = [identity] * (n + 1)
    through = None
    remaining = n
    allowance = n.bit_length() - 1
    stream = iter(edits)
    for pos, code, key in stream:
        if cursor is None:
            for j in range(pos):
                cuts[j + 1] = cuts[j].translate(live[j])
            for j in range(n - 1, pos, -1):
                cuts[j] = live[j].translate(cuts[j + 1])
        elif pos != cursor:
            distance = abs(pos - cursor)
            if distance > allowance:
                remaining -= distance - allowance
                if remaining < 0:
                    rest = chain(((pos, code, key),), stream)
                    del cuts
                    return _tree(kind, book, live, source, rest, identity, output)
            if pos > cursor:
                # The previous full report already computed this prefix.
                cuts[cursor + 1] = (through if through is not None else
                                    cuts[cursor].translate(live[cursor]))
                if distance > 1:
                    for j in range(cursor + 1, pos):
                        cuts[j + 1] = cuts[j].translate(live[j])
            else:
                cuts[cursor] = live[cursor].translate(cuts[cursor + 1])
                if distance > 1:
                    for j in range(cursor - 1, pos, -1):
                        cuts[j] = live[j].translate(cuts[j + 1])
        cursor = pos
        step = live[pos] = book[code]
        before, after = cuts[pos], cuts[pos + 1]
        if kind == "charge":
            output.append(after[step[before[key]]])
        else:
            through = before.translate(step)
            table = through.translate(after)
            output.append(_report(kind, table, source, key))
    return tuple(output)


def optimized(payload):
    return _cursor(*_prepare(payload))


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def job(kind, rules, n, source, positions):
        initial = tuple(pick(len(rules)) for _ in range(n))
        edits = []
        for pos in positions:
            code = pick(len(rules))
            if kind == "palette":
                key = None
            elif kind == "transfer":
                key = rules[pick(len(rules))][1]
            else:
                key = 24 + pick(208)
            edits.append((pos, code, key))
        return kind, rules, initial, source, tuple(edits)

    effects = []
    for _ in range(32):
        lo = pick(168)
        width = 16 + pick(257 - lo - 16)
        effects.append((lo, lo + width, 1 + pick(width - 1)))
    icon = bytes(pick(256) for _ in range(400))
    frames = [i // 2 for i in range(176 + pick(64))]
    first = job("palette", tuple(effects), 128, icon, frames)

    routes = []
    for i in range(192):
        target = pick(255)
        routes.append((i, target + (target >= i)))
    start = pick(32)
    second = job("transfer", tuple(routes), 256, None,
                 range(start, start + 160 + pick(48)))

    rates = (-6, -4, -3, -1, 0, 1, 3, 4, 6)
    pos = 96 + pick(64)
    walk = []
    for _ in range(192 + pick(64)):
        pos = max(0, min(255, pos + pick(5) - 2))
        walk.append(pos)
    third = job("charge", rates, 256, None, walk)
    scattered = [pick(128) for _ in range(152 + pick(48))]
    adverse = job("palette", tuple(effects), 128, icon, scattered)
    return {"first": first, "second": second, "third": third, "adverse": adverse}
