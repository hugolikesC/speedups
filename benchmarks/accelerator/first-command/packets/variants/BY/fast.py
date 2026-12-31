"""One-call textile studio calculations on the fixed job formats."""


def _cost(designs, stock):
    total = 0
    n = len(designs)
    if n <= 2 or len(stock) <= 2:
        for width, length, qty, finish in designs:
            for span, trim, price, fee in stock:
                if width <= span:
                    total += (length + trim) * qty * price + finish + fee
        return total

    # Accumulate the designs that fit each successive bolt.
    panels = sorted(designs)
    i = units = fabric = finishing = 0
    for span, trim, price, fee in sorted(stock):
        while i < n and panels[i][0] <= span:
            _, length, qty, finish = panels[i]
            fabric += length * qty
            units += qty
            finishing += finish
            i += 1
        total += (fabric + trim * units) * price + finishing + i * fee
    return total


def _register(state, schedule, ticks):
    if not ticks:
        return state
    cycles, tail = divmod(ticks, len(schedule))
    start = z = complex(state[0], state[1])
    turn = 1
    positions = turns = 0
    for i, (a, b, _, _) in enumerate(schedule):
        if i == tail:
            last, orient, subtotal, weights = z, turn, positions, turns
            if not cycles:
                break
        unit = complex(a[0], b[0])
        z = unit * z + complex(a[4], b[4])
        turn *= unit
        positions += z
        turns += turn

    if cycles:
        # Consecutive cycle starts differ by d, turn*d, turn*turn*d, ...
        d = z - start
        if turn == 1:
            shift = cycles * d
            offsets = shift * (cycles - 1) * 0.5
        else:
            # Every four consecutive differences cancel.
            shift = (0, 1, 1 + turn, 1 + turn + turn * turn)[cycles % 4] * d
            offsets = (cycles * d - shift) / (1 - turn)
        last += orient * shift
        subtotal += cycles * positions + turns * offsets + weights * shift
    return (int(last.real), int(last.imag),
            state[2] + int(subtotal.real), state[3] + int(subtotal.imag))


def _cut(nxt, waste, requests):
    size = len(nxt)
    # Each movement adds this fixed advance plus the trim, modulo size.
    advance = nxt[0] - waste[0]
    gap = 0
    out = []
    for start, ticks in requests:
        p, left = start, ticks
        while left and not waste[p]:
            p = nxt[p]
            left -= 1
            if p == start:
                break
        loss = waste[p] if left else 0
        if loss and left > 1:
            if not gap:
                # All trims land at the same phase. Measure its return once.
                reset = pos = nxt[p]
                gap = 1
                while not waste[pos]:
                    pos = nxt[pos]
                    if pos == reset:
                        break
                    gap += 1
                amount = waste[pos]
            loss += (left - 1) // gap * amount
        out.append(((start + ticks * advance + loss) % size, loss))
    return tuple(out)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            value = _cost(data["designs"], data["stock"])
        elif kind == "ranges":
            n = data["n"]
            length = 6 * data["margin"] + (n + 2) * data["pitch"]
            value = n * (n + 1) * data["height"] * length // 6
        elif kind == "step":
            value = _register(*data)
        elif kind == "walk":
            value = _cut(*data)
        else:
            raise ValueError("Unknown studio job")
        answers.append(value)
    return tuple(answers)
