"""Exact ordered summaries after each point edit, with a movable split."""

from random import Random


def label():
    return (
        "Update unmatched parentheses during local text edits",
        "Track the endpoint and heading while editing a route",
        "Track covered and double-booked hours while adjusting shifts",
        "Reassign shifts in scattered order across the roster",
    )


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def walk(n, count):
        pos = draw(n // 4)
        direction = 1
        for _ in range(count):
            yield pos
            step = (-1, 0, 1, 1, 1, 2)[draw(6)]
            if not 0 <= pos + step * direction < n:
                direction = -direction
            pos += step * direction

    def leg():
        return draw(4), draw(17) - 8, draw(17) - 8

    def shift():
        duration = 3 + draw(7)
        return ((1 << duration) - 1) << (draw(7) * 24 + draw(25 - duration))

    n = 128
    text = "".join("(.)."[draw(4)] for _ in range(n))
    typing = tuple((i, "()."[draw(3)]) for i in walk(n, 160))
    route = tuple(leg() for _ in range(n))
    reroute = tuple((i, leg()) for i in walk(n, 112))
    roster = tuple(shift() for _ in range(n))
    local = tuple((i, shift()) for i in walk(n, 160))
    scattered = tuple((draw(n), shift()) for _ in range(160))
    return {
        "first": ("text", text, typing),
        "second": ("route", route, reroute),
        "third": ("roster", roster, local),
        "adverse": ("roster", roster, scattered),
    }


def direct(payload):
    tag, initial, edits = payload
    answers = []
    if tag == "text":
        values = [1 if ch == "(" else -1 if ch == ")" else 0 for ch in initial]
        for i, ch in edits:
            delta = 1 if ch == "(" else -1 if ch == ")" else 0
            if answers and values[i] == delta:
                answers.append(answers[-1])
                continue
            values[i] = delta
            depth = low = 0
            for v in values:
                depth += v
                if depth < low:
                    low = depth
            answers.append((-low, depth - low))
    elif tag == "route":
        values = list(initial)
        for i, leg in edits:
            if answers and values[i] == leg:
                answers.append(answers[-1])
                continue
            values[i] = leg
            turn = x = y = 0
            for t, u, v in values:
                if turn == 1:
                    u, v = -v, u
                elif turn == 2:
                    u, v = -u, -v
                elif turn == 3:
                    u, v = v, -u
                x += u
                y += v
                turn = (turn + t) & 3
            answers.append((turn, x, y))
    else:
        values = list(initial)
        for i, mask in edits:
            if answers and values[i] == mask:
                answers.append(answers[-1])
                continue
            values[i] = mask
            seen = overlap = 0
            for m in values:
                overlap |= seen & m
                seen |= m
            answers.append((seen, overlap))
    return tuple(answers)


def _symbol(ch):
    if ch == "(":
        return 0, 1
    if ch == ")":
        return 1, 0
    return 0, 0


def _balance(a, b):
    # Only left opens can pair with right closes.
    k = a[1] if a[1] < b[0] else b[0]
    return a[0] + b[0] - k, a[1] + b[1] - k


def _leg(value):
    return value


def _compose(a, b):
    turn, x, y = a
    t, u, v = b
    if turn == 1:
        u, v = -v, u
    elif turn == 2:
        u, v = -u, -v
    elif turn == 3:
        u, v = v, -u
    return (turn + t) & 3, x + u, y + v


def _hours(mask):
    return mask, 0


def _coverage(a, b):
    return a[0] | b[0], a[1] | b[1] | (a[0] & b[0])


def _ops(tag):
    if tag == "text":
        return _symbol, _balance, (0, 0)
    if tag == "route":
        return _leg, _compose, (0, 0, 0)
    return _hours, _coverage, (0, 0)


def _tree(rows, first, rest, encode, join, identity, answers):
    """Bottom-up segment tree, also usable as a mid-stream fallback."""
    size = 1 << (len(rows) - 1).bit_length()
    tree = [identity] * (2 * size)
    tree[size:size + len(rows)] = rows
    i, value = first
    tree[size + i] = encode(value)
    for p in range(size - 1, 0, -1):
        tree[p] = join(tree[2*p], tree[2*p + 1])
    answers.append(tree[1])
    for i, value in rest:
        p = size + i
        update = encode(value)
        while update != tree[p]:
            tree[p] = update
            if p == 1:
                break
            p >>= 1
            update = join(tree[2*p], tree[2*p + 1])
        answers.append(tree[1])
    return tuple(answers)


def _split(rows, first, rest, encode, join, identity, answers):
    """Prefix through the latest edit, suffix after it, one shared sentinel."""
    n = len(rows)
    if n <= 8:
        return _tree(rows, first, rest, encode, join, identity, answers)
    height = (n - 1).bit_length()
    budget = n // 4
    edge = [identity] * (n + 1)
    pos, value = first
    rows[pos] = encode(value)
    for j in range(pos + 1):
        edge[j] = join(edge[j - 1], rows[j])
    for j in range(n - 1, pos, -1):
        edge[j] = join(rows[j], edge[j + 1])
    answers.append(join(edge[pos], edge[pos + 1]))

    for i, value in rest:
        new = encode(value)
        if rows[i] == new:
            answers.append(answers[-1])
            continue
        distance = i - pos
        cost = distance + 1 if distance > 0 else 2 - distance
        if cost > height:
            budget -= cost - height
            if budget < 0:
                del edge
                return _tree(rows, (i, value), rest, encode, join, identity, answers)
        if distance < 0:
            for j in range(pos, i, -1):
                edge[j] = join(rows[j], edge[j + 1])
        elif distance > 1:
            for j in range(pos + 1, i):
                edge[j] = join(edge[j - 1], rows[j])
        rows[i] = new
        edge[i] = join(edge[i - 1], new)
        answers.append(join(edge[i], edge[i + 1]))
        pos = i
    return tuple(answers)


def _run(payload, engine):
    tag, initial, edits = payload
    if not edits:
        return ()
    encode, join, identity = _ops(tag)
    rows = [encode(v) for v in initial]
    stream = iter(edits)
    return engine(rows, next(stream), stream, encode, join, identity, [])


def strong(payload):
    return _run(payload, _tree)


def optimized(payload):
    return _run(payload, _split)
