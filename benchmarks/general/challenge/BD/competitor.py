"""Repair a tape of transition columns, with packed parity for simple text."""


def _columns(kind):
    zero, one, two, three = (0, 0), (1, 0), (2, 0), (3, 0)
    clear = (zero,) * 4
    if kind == "config":
        # A byte normally consumes a pending escape.
        symbols = [(zero, one, zero, one)] * 256
        symbols[34] = (one, zero, zero, one)
        symbols[44] = ((0, 1), one, zero, one)
        symbols[92] = (two, three, zero, one)
        symbols[10] = clear
        return symbols
    symbols = [(zero, one, two, three)] * 256
    if kind == "kits":
        symbols[83] = (one,) * 4
        symbols[70] = (two,) * 4
        symbols[80] = (zero, three, two, three)
        symbols[66] = (zero, one, three, three)
        symbols[88] = clear
        symbols[67] = (zero, zero, zero, (0, 1))
    elif kind == "meter":
        symbols[76] = clear
        symbols[77] = ((0, 2),) * 4
        symbols[72] = ((1, 3), (2, 4), (3, 6), (3, 9))
    else:
        raise ValueError(kind)
    return symbols


def _tape(kind, initial, edits, answers):
    symbols = _columns(kind)
    tape = [symbols[c] for c in initial]
    # path[i+1] references the actual (exit, contribution) of tape[i].
    path = [(0, 0)]
    state = total = 0
    for column in tape:
        step = column[state]
        path.append(step)
        state, fee = step
        total += fee
    answers.append((total, state))

    for p, d, added in edits:
        state = path[p][0]
        if d == 1 and len(added) == 1:
            column = symbols[added[0]]
            tape[p] = column
            i = p + 1
            step = column[state]
            old = path[i]
            if step is old:
                # The column must still change for possible future entry states.
                answers.append(answers[-1])
                continue
            previous, charge = old
            path[i] = step
            state, fee = step
            total += fee - charge
        elif d == 1 and not added:
            tape.pop(p)
            previous, charge = path.pop(p + 1)
            total -= charge
            i = p
        elif d == 0 and len(added) == 1:
            previous = state
            column = symbols[added[0]]
            tape.insert(p, column)
            step = column[state]
            i = p + 1
            path.insert(i, step)
            state, fee = step
            total += fee
        else:
            end = p + d
            previous = path[end][0]
            for _, charge in path[p + 1:end + 1]:
                total -= charge
            columns = [symbols[c] for c in added]
            fresh = []
            for column in columns:
                step = column[state]
                fresh.append(step)
                state, fee = step
                total += fee
            tape[p:end] = columns
            path[p + 1:end + 1] = fresh
            i = p + len(added)

        while state != previous and i < len(tape):
            step = tape[i][state]
            i += 1
            previous, charge = path[i]
            path[i] = step
            state, fee = step
            total += fee - charge
        answers.append((total, path[-1][0]))


def _line(initial, edits, answers):
    # One byte lane per character. High sign extension encodes EOF parity.
    raw = bytearray(initial)
    commas = int.from_bytes(initial.translate(b'\0' * 44 + b'\1' + b'\0' * 211), "little")
    odd = 0
    if 34 in raw:
        lanes = bytearray(len(raw))
        parity = 0
        for i, c in enumerate(raw):
            if c == 34:
                parity ^= 255
            lanes[i] = parity
        odd = int.from_bytes(lanes, "little", signed=True)
    answers.append(((commas & ~odd).bit_count(), int(odd < 0)))
    for p, d, added in edits:
        if d != 1 or len(added) != 1 or added[0] in (10, 92):
            raw[p:p + d] = added
            _tape("config", raw, edits, answers)
            return
        old, new = raw[p], added[0]
        raw[p] = new
        if (old == 34) != (new == 34):
            odd ^= -1 << (8 * p)
        if (old == 44) != (new == 44):
            commas ^= 1 << (8 * p)
        answers.append(((commas & ~odd).bit_count(), int(odd < 0)))


def competitor(payload):
    kind, initial, edits = payload
    answers = []
    if kind == "config" and 10 not in initial and 92 not in initial:
        _line(initial, iter(edits), answers)
    else:
        _tape(kind, initial, edits, answers)
    return tuple(answers)
