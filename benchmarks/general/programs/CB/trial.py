"""Jump over repeated actions while preserving state, tally and ordered bytes."""

from random import Random


def label():
    return (
        "Tank controller with pump speed events and an energy score",
        "Halftone printing with two previous pixel errors",
        "Weighted job dispatch with a worker switch count",
        "Weighted job dispatch with long nonrepeating credit sequences",
    )


def cases(seed):
    rand = Random(seed).random

    def pick(low, high):
        return low + int(rand() * (high - low + 1))

    def duration():
        return pick(720, 960)

    tank = tuple((pick(4, 6) if i % 2 == 0 else pick(1, 3), duration())
                 for i in range(5))
    gray = tuple((pick(1, 7) if i % 2 == 0 else pick(8, 14), duration())
                 for i in range(5))
    weights = tuple(((pick(1, 7), pick(1, 7), pick(1, 7)), duration())
                    for _ in range(5))
    varied = []
    for _ in range(5):
        a = pick(700, 1300)
        varied.append(((a, a + 1, pick(300, 1700)), duration()))
    return {
        "first": ("tank", (pick(9, 17), 0), tank),
        "second": ("print", (0, 0), gray),
        "third": ("dispatch", (0, 0, 0, -1), weights),
        "adverse": ("dispatch", (0, 0, 0, -1), tuple(varied)),
    }


# One-step definitions. The total and the bytes never feed back into state.
def _tank(state, incoming):
    depth, speed = state
    previous = speed
    if depth >= 20 and speed < 7:
        speed += 1
    elif depth <= 8 and speed:
        speed -= 1
    event = bytes((speed,)) if speed != previous else b""
    return (max(0, depth + incoming - speed), speed), speed * speed, event


def _print(state, gray):
    last, older = state
    value = gray + (3 * last + older + 2) // 4
    if value >= 8:
        return (value - 15, last), 1, b"\xff"
    return (value, last), 0, b"\x00"


def _dispatch(state, weights):
    x, y, z, last = state
    a, b, c = weights
    x, y, z = x + a, y + b, z + c
    if x >= y and x >= z:
        x -= a + b + c
        winner = 0
    elif y >= z:
        y -= a + b + c
        winner = 1
    else:
        z -= a + b + c
        winner = 2
    return (x, y, z, winner), last >= 0 and last != winner, bytes((winner,))


# The strong controls fuse the steps and keep scalar state in local variables.
def _tank_run(state, incoming, n, out):
    depth, speed = state
    score = 0
    for _ in range(n):
        if depth >= 20 and speed < 7:
            speed += 1
            out.append(speed)
        elif depth <= 8 and speed:
            speed -= 1
            out.append(speed)
        depth += incoming - speed
        if depth < 0:
            depth = 0
        score += speed * speed
    return (depth, speed), score


def _print_run(state, gray, n, out):
    last, older = state
    start = len(out)
    for _ in range(n):
        value = gray + (3 * last + older + 2) // 4
        older = last
        if value >= 8:
            last = value - 15
            out.append(255)
        else:
            last = value
            out.append(0)
    return (last, older), out.count(255, start)


def _dispatch_run(state, weights, n, out):
    x, y, z, last = state
    a, b, c = weights
    debit = a + b + c
    switches = 0
    for _ in range(n):
        x += a
        y += b
        z += c
        if x >= y and x >= z:
            x -= debit
            winner = 0
        elif y >= z:
            y -= debit
            winner = 1
        else:
            z -= debit
            winner = 2
        if last != winner and last >= 0:
            switches += 1
        out.append(winner)
        last = winner
    return (x, y, z, last), switches


def _ops(kind):
    if kind == "tank":
        return _tank, _tank_run
    if kind == "print":
        return _print, _print_run
    if kind == "dispatch":
        return _dispatch, _dispatch_run
    raise ValueError(kind)


def direct(payload):
    kind, state, runs = payload
    step, _ = _ops(kind)
    total = 0
    out = bytearray()
    for action, count in runs:
        for _ in range(count):
            state, delta, piece = step(state, action)
            total += delta
            out.extend(piece)
    return state, total, bytes(out)


def strong(payload):
    kind, state, runs = payload
    _, advance = _ops(kind)
    total = 0
    out = bytearray()
    for action, count in runs:
        state, delta = advance(state, action, count, out)
        total += delta
    return state, total, bytes(out)


def _repeat(out, start, copies, tail):
    width = len(out) - start
    if not width:
        return
    # At most one byte per transition and at most 64 probed transitions.
    units = min(copies, 4096 // width)
    tile = out[start:]
    tile *= units
    chunks, extra = divmod(copies, units)
    for _ in range(chunks):
        out.extend(tile)
    remaining = extra * width + tail
    if remaining:
        out.extend(memoryview(tile)[:remaining])


def jump(state, runs, step, advance):
    """Run a pure transition with a fused fallback and up to one byte per step."""
    total = 0
    out = bytearray()
    for action, count in runs:
        if count < 96:
            state, delta = advance(state, action, count, out)
            total += delta
            continue
        seen = {state: 0}
        history = [(state, total, len(out))]
        limit = min(64, count // 12)
        for i in range(1, limit + 1):
            state, delta, piece = step(state, action)
            total += delta
            out.extend(piece)
            j = seen.setdefault(state, i)
            if j != i:
                # The observed period ends at i. Recover the residual prefix
                # from its recorded endpoint, including the final state.
                copies, rest = divmod(count - i, i - j)
                _, base, start = history[j]
                state, partial, end = history[j + rest]
                total += copies * (total - base) + partial - base
                _repeat(out, start, copies, end - start)
                break
            history.append((state, total, len(out)))
        else:
            # Prefix is already committed. Only the suffix needs fused work.
            state, delta = advance(state, action, count - limit, out)
            total += delta
    return state, total, bytes(out)


def optimized(payload):
    kind, state, runs = payload
    step, advance = _ops(kind)
    return jump(state, runs, step, advance)
