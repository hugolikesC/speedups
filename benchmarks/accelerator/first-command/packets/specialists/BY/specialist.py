"""Exact calculations for the four fixed textile planning operations."""


def _samples(data):
    designs, stock = data["designs"], data["stock"]
    total = 0
    # With at most three comparisons per longer-table row, skip both sorts.
    if len(designs) <= 3 or len(stock) <= 3:
        for width, length, quantity, finish in designs:
            for usable, trim, price, handling in stock:
                if usable >= width:
                    total += (length + trim) * price * quantity + handling + finish
        return total

    bolts = sorted(stock)
    count = rates = extras = fees = 0
    for width, length, quantity, finish in sorted(designs, reverse=True):
        while bolts and bolts[-1][0] >= width:
            _, trim, price, handling = bolts.pop()
            count += 1
            rates += price
            extras += trim * price
            fees += handling
        total += (length * rates + extras) * quantity + fees + count * finish
    return total


def _swatches(data):
    n = data["n"]
    return n * (n + 1) * data["height"] * (
        6 * data["margin"] + (n + 2) * data["pitch"]
    ) // 6


def _register(data):
    state, schedule, ticks = data
    if not ticks:
        return state
    x, y, sx, sy = state
    blocks, tail = divmod(ticks, len(schedule))
    if blocks < 2:
        remaining = (schedule + schedule)[:ticks] if blocks else schedule[:tail]
    else:
        # Each (a,b) acts by (x,y) -> (a*x+b*y, a*y-b*x). Track the
        # rotation and the actual state at every prefix of one period.
        a, b = 1, 0
        px, py = x, y
        ax = ay = u = v = 0
        for row, other, _, _ in schedule:
            c, d, _, _, tx = row
            px, py = c * px + d * py + tx, c * py - d * px + other[-1]
            a, b = c * a - d * b, c * b + d * a
            ax += px
            ay += py
            u += a
            v += b

        # Block j starts at (x,y) + z[j]. With displacement D after
        # the first block and rotation R, z[j+1] = D + R*z[j].
        dx, dy = px - x, py - y
        if a == 1:
            zx, zy = blocks * dx, blocks * dy
            sum_x = zx * (blocks - 1) // 2
            sum_y = zy * (blocks - 1) // 2
        else:
            # Four rotations cancel D. Compute z[blocks] and use
            # (I-R) sum(z[0:blocks]) = blocks*D - z[blocks].
            zx = zy = 0
            for _ in range(blocks % 4):
                zx, zy = dx + a * zx + b * zy, dy + a * zy - b * zx
            fx, fy = blocks * dx - zx, blocks * dy - zy
            sum_x, sum_y = (fx + b * fy) // 2, (fy - b * fx) // 2

        # The summed prefix rotations map the start offsets to their
        # contribution to the cumulative errors over complete blocks.
        sx += blocks * ax + u * sum_x + v * sum_y
        sy += blocks * ay + u * sum_y - v * sum_x
        x += zx
        y += zy
        remaining = schedule[:tail]

    for row, other, _, _ in remaining:
        a, b, _, _, tx = row
        x, y = a * x + b * y + tx, a * y - b * x + other[-1]
        sx += x
        sy += y
    return x, y, sx, sy


def _cutting(data):
    nxt, waste, requests = data
    size = len(waste)
    stride = (nxt[0] - waste[0]) % size
    # Before a trim every step is the same rotation. Each reverse walk
    # ends at the preceding protected position on this rotation cycle.
    first = [0] * size
    charge = list(waste)
    reset = 0
    for hit, amount in enumerate(waste):
        if amount:
            reset = nxt[hit]  # All trims end at the same phase.
            first[hit] = 1
            pos = (hit - stride) % size
            delay = 2
            while not waste[pos]:
                first[pos] = delay
                charge[pos] = amount
                delay += 1
                pos = (pos - stride) % size

    # A zero delay marks a cycle with no trim. Its charge is also zero.
    gap = first[reset] or 1
    repeat = charge[reset]
    answers = []
    for phase, count in requests:
        when = first[phase]
        if 0 < when <= count:
            loss = charge[phase] + (count - when) // gap * repeat
        else:
            loss = 0
        answers.append(((phase + count * stride + loss) % size, loss))
    return tuple(answers)


def solve(jobs):
    """Consume the studio's fixed formulas in order, ignoring source text."""
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            value = _samples(data)
        elif kind == "ranges":
            value = _swatches(data)
        elif kind == "step":
            value = _register(data)
        elif kind == "walk":
            value = _cutting(data)
        else:
            raise ValueError("unknown job kind")
        answers.append(value)
    return tuple(answers)
