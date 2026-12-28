"""Shared jumps across repeated schedules, with ordered byte output."""

from random import Random


def _layout(width, schedule, used, rounds, cost):
    lines = bytearray()
    for _ in range(rounds):
        for size in schedule:
            if used + size > width:
                lines.append(used)
                cost += (width - used) ** 2
                used = size
            else:
                used += size
    return used, cost, bytes(lines)


def _dither(scale, schedule, residual, rounds, lit):
    pixels = bytearray()
    for _ in range(rounds):
        for level in schedule:
            residual += level
            on = residual >= scale
            if on:
                residual -= scale
                lit += 1
            pixels.append(on)
    return residual, lit, bytes(pixels)


def _dispatch(workers, schedule, cursor, rounds, skips):
    assigned = bytearray()
    for _ in range(rounds):
        for eligible in schedule:
            while not (eligible & (1 << cursor)):
                cursor = (cursor + 1) % workers
                skips += 1
            assigned.append(cursor)
            cursor = (cursor + 1) % workers
    return cursor, skips, bytes(assigned)


def _inventory(capacity, schedule, stock, rounds, lost):
    events = bytearray()
    for _ in range(rounds):
        for change in schedule:
            stock += change
            if stock < 0:
                events.extend((0, -stock))
                lost -= stock
                stock = 0
            elif stock > capacity:
                events.extend((1, stock - capacity))
                stock = capacity
    return stock, lost, bytes(events)


def _kernel(kind):
    if kind == "layout":
        return _layout
    if kind == "dither":
        return _dither
    if kind == "dispatch":
        return _dispatch
    if kind == "inventory":
        return _inventory
    raise ValueError("unknown schedule")


def direct(payload):
    kind, limit, schedule, requests = payload
    run = _kernel(kind)
    return tuple(run(limit, schedule, *q) for q in requests)


def strong(payload):
    """Memoize fused blocks and remainders, and collapse fixed points."""
    kind, limit, schedule, requests = payload
    run = _kernel(kind)
    blocks = {}
    tails = {}
    results = []
    for state, n, total in requests:
        if n < 8:
            results.append(run(limit, schedule, state, n, total))
            continue
        count, tail = divmod(n, 8)
        parts = []
        while count:
            block = blocks.get(state)
            if block is None:
                block = blocks[state] = run(limit, schedule, state, 8, 0)
            new, gain, label = block
            if state == new:
                total += count * gain
                if label:
                    parts.append(label * count)
                break
            parts.append(label)
            total += gain
            state = new
            count -= 1
        if tail:
            key = state, tail
            suffix = tails.get(key)
            if suffix is None:
                suffix = tails[key] = run(limit, schedule, state, tail, 0)
            state, gain, label = suffix
            total += gain
            parts.append(label)
        results.append((state, total, b"".join(parts)))
    return tuple(results)


def _publish(states, edges, index):
    """Install every rotation of a cycle using one tape and two prefix arrays."""
    sums, offsets, chunks = [0], [0], []
    for state in states:
        _, gain, label = edges[state]
        sums.append(sums[-1] + gain)
        offsets.append(offsets[-1] + len(label))
        chunks.append(label)
    tape = b"".join(chunks)
    for i, state in enumerate(states):
        index[state] = i, states, sums, offsets, tape


def optimized(payload):
    """Discover cycles online and share their summaries across clients."""
    kind, limit, schedule, requests = payload
    run = _kernel(kind)
    edges, index = {}, {}
    results = []
    misses = 0
    for state, n, total in requests:
        if n < 8:
            results.append(run(limit, schedule, state, n, total))
            continue
        hit = index.get(state)
        if hit is None and misses == 2:
            results.append(run(limit, schedule, state, n, total))
            continue
        parts = []
        if hit is None:
            seen = {}
            while n and len(seen) < 32:
                seen[state] = len(seen)
                edge = edges.get(state)
                if edge is None:
                    edge = edges[state] = run(limit, schedule, state, 1, 0)
                state, gain, label = edge
                total += gain
                parts.append(label)
                n -= 1
                hit = index.get(state)
                if hit is not None:
                    break
                if state in seen:
                    _publish(tuple(seen)[seen[state]:], edges, index)
                    hit = index[state]
                    break
            if hit is None:
                misses += 1
                if misses == 2:
                    edges.clear()
        if n:
            if hit is None:
                state, total, label = run(limit, schedule, state, n, total)
                parts.append(label)
            else:
                i, states, sums, offsets, tape = hit
                turns, j = divmod(i + n, len(states))
                state = states[j]
                total += turns * sums[-1] + sums[j] - sums[i]
                if tape:
                    a, b = offsets[i], offsets[j]
                    if turns == 0:
                        parts.append(tape[a:b])
                    else:
                        if a:
                            parts.append(tape[a:])
                            turns -= 1
                        if turns:
                            parts.append(tape * turns)
                        if b:
                            parts.append(tape[:b])
        results.append((state, total, b"".join(parts)))
    return tuple(results)


def label():
    return ("Wrap repeated report rows and score line slack",
            "Dither repeating grayscale strips with carried pixel error",
            "Rotate ticket assignments through eligible staff",
            "Forecast stock from varied starting levels over short horizons")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def queries(states, users, low, spread):
        return tuple((draw(states), low + draw(spread), draw(500))
                     for _ in range(users))

    widths = tuple(5 + draw(7) for _ in range(4))
    levels = tuple(1 + draw(14) for _ in range(5))
    shifts = tuple((65535 ^ draw(65536)) | draw(65536) | (1 << draw(16))
                   for _ in range(4))
    orders = (7 + draw(8), -5 - draw(6), 16 + draw(4), -7 - draw(5))
    return {
        "first": ("layout", 43, widths, queries(44, 24, 65, 86)),
        "second": ("dither", 16, levels, queries(16, 20, 65, 86)),
        "third": ("dispatch", 16, shifts, queries(16, 22, 65, 86)),
        "adverse": ("inventory", 4096, orders, queries(4097, 58, 12, 21)),
    }
