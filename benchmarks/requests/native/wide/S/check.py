"""Fresh per-frame replay and pixel-level checks for the stencil editor."""

from workload import cases, special


def require(condition, context):
    if not condition:
        raise AssertionError(context)


def scalar(value):
    return (value is None or type(value) is int and abs(value) <= 10**18 or
            type(value) in (bytes, str) and len(value) <= 2048)


def fresh(data, count, compute, page):
    memo, heights = {}, {}

    def read(i):
        require(type(i) is int and 0 <= i < len(data), ("read", i))
        return data[i]

    def visit(q):
        require(type(q) is int and 0 <= q < count, ("question", q))
        if q in memo:
            return memo[q]
        height = 1

        def ask(child):
            nonlocal height
            require(type(child) is int and 0 <= child < q, ("child", q, child))
            result = visit(child)
            height = max(height, 1 + heights[child])
            return result

        result = compute(q, read, ask)
        require(scalar(result), ("answer", q))
        memo[q], heights[q] = result, height
        return result

    result = tuple(map(visit, page))
    return result, len(memo), max(heights.values(), default=0)


def compare(got, expected, context):
    require(type(got) is tuple and len(got) == len(expected), context)
    for i, (a, b) in enumerate(zip(got, expected)):
        require(type(a) is type(b) and a == b, (context, i, a, b))


def pixels(data, card):
    """Separate geometric oracle using sets of coordinates."""
    def points(pos, dx=0, dy=0):
        return {(x + dx, y + dy) for y in range(16) for x in range(16)
                if data[pos + y] & (1 << x) and 0 <= x + dx < 16 and 0 <= y + dy < 16}

    def blend(a, b, mode):
        return {"add": set.union, "cut": set.difference, "clip": set.intersection}[mode](a, b)

    def packed(mask):
        return sum(1 << (y * 16 + x) for x, y in mask).to_bytes(32, "little")

    g = 768 + 4 * (card // 16)
    base, extra, mode, on = data[g:g + 4]
    group = points(16 * base)
    if on and extra is not None:
        group = blend(group, points(16 * extra), mode)
    p = 896 + 20 * card
    local = points(p, data[p + 16], data[p + 17])
    ink = blend(group, local, data[p + 18]) if data[p + 19] else group
    if ink:
        xs, ys = zip(*ink)
        box = bytes((min(xs), min(ys), max(xs) + 1, max(ys) + 1))
        warning = "edge" if any(x in (0, 15) or y in (0, 15) for x, y in ink) else "clear"
        width, height = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    else:
        box, width, height, warning = None, 0, 0, "empty"
    return packed(group), packed(local), packed(ink), box, len(ink), width, height, warning


def check(seed):
    (initial, count, compute, frames), = cases(seed).values()
    require(type(initial) is tuple and len(initial) == 11136 and all(map(scalar, initial)), seed)
    require(type(count) is int and count == 3664 and len(frames) == 112, seed)
    engine, data = special(initial, count, compute), list(initial)

    def play(edits, page):
        require(type(edits) is dict and type(page) is tuple and len(page) <= 256, seed)
        for i, value in edits.items():
            require(type(i) is int and 0 <= i < len(data) and scalar(value), ("edit", i))
            data[i] = value
        expected, size, depth = fresh(data, count, compute, page)
        supplied = edits.copy()
        got = engine.apply(supplied, page)
        require(supplied == edits and depth <= 24, seed)
        supplied.clear()
        compare(got, expected, (seed, page[:2]))
        return got, size, depth

    total = reached = height = 0
    for t, (edits, page) in enumerate(frames):
        result, size, depth = play(edits, page)
        total += len(page)
        reached += size
        height = max(height, depth)
        if t % 7 == 4:
            before = result
        if t % 7 == 6:
            compare(result, before, ("undo", seed, t))
    require(1800 <= total <= 20000 and reached <= 80000, seed)

    # Open every auxiliary inspector, including those the editing sessions skipped.
    for q in range(0, count, 256):
        play({}, tuple(reversed(range(q, min(q + 256, count)))))
    for card in range(512):
        face = 592 + 6 * card
        page = (48 + card // 16, 80 + card, *range(face, face + 6))
        compare(engine.apply({}, page), pixels(data, card), (seed, card))

    # Absent link, identical operands, hidden changes and off-canvas translations.
    play({769: None, 915: 0}, ())
    play({768: 47, 769: 47, 770: "cut"}, (597, 593, 597))
    play({769: 0, 771: 0, 896: 65535, 911: 65535}, ())
    play({0: 17, 912: -15, 913: 15}, (48,))
    for x, y in ((15, -15), (-16, 1), (16, 0), (0, 10**18), (-10**18, -1), (0, 0)):
        got, _, _ = play({771: 1, 912: x, 913: y, 915: 1}, (48, 80, *range(592, 598)))
        compare(got, pixels(data, 0), (x, y))

    # An equal-looking replacement must follow the new master on later edits.
    play({768: 0, 769: None, 915: 0, **{16 + i: data[i] for i in range(16)}}, (48, 592))
    play({768: 1}, ())
    play({16: data[16] ^ 1}, (592, 48, 592))
    print(f"seed {seed} OK, {total} requests, {reached} reached pairs, depth {height}")


if __name__ == "__main__":
    check(1)
    check(2)
