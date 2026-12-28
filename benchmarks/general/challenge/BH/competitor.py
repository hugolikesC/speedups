"""Retain the unaffected end of a dependency slice across program splices."""


def _blend(old, sources, params, index, memo):
    ink, alpha = params
    if not sources:
        return ink
    base = old[sources[0]]
    overlay = ink if len(sources) == 1 else old[sources[1]]
    key = base, overlay, alpha
    value = memo.get(key)
    if value is None:
        value = bytes([b + ((a - b) * alpha >> 8) for a, b in zip(overlay, base)])
        memo[key] = value
    return value


def _inventory(old, sources, params, index, memo):
    audited, arrivals, sales = params
    start = old[sources[0]] if sources else audited
    weekend = index % 7 >= 5
    key = start, arrivals, sales, weekend
    value = memo.get(key)
    if value is None:
        if weekend:
            value = tuple([v if (v := a + b - c - c) > 0 else 0
                           for a, b, c in zip(start, arrivals, sales)])
        else:
            value = tuple([v if (v := a + b - c) > 0 else 0
                           for a, b, c in zip(start, arrivals, sales)])
        memo[key] = value
    return value


def _revise(old, sources, text, index, memo):
    if not sources:
        return f"Revision {index + 1} / {text}"
    body = old[sources[0]]
    if len(sources) > 1:
        return body + "\n" + text + old[sources[1]].partition("\n")[0]
    key = body, text
    result = memo.get(key)
    if result is None:
        result = "\n".join([text + line for line in map(str.strip, body.splitlines()) if line])
        memo[key] = result
    return result


def _poses(initial, edits):
    # Keep dense affine updates in a single loop. Only the prefix survives
    # an edit, and a stage's right-hand sides all read the preceding state.
    rows, history, answers = [], [list(initial)], []
    for at, drop, new in edits:
        rows[at:at + drop] = new
        del history[at + 1:]
        state = history[-1]
        for stage in rows[at:]:
            before = state
            state = before.copy()
            for dst, parents, local in stage:
                if parents:
                    a, b, x, y = before[parents[0]]
                    c, d, u, v = local
                    state[dst] = (a*c - b*d, a*d + b*c, x + a*u - b*v, y + b*u + a*v)
                else:
                    state[dst] = local
            history.append(state)
        answers.append(tuple(state))
    return tuple(answers)


def competitor(payload):
    kind, initial, edits = payload
    if kind == "poses":
        return _poses(initial, edits)
    if kind == "stock":
        evaluate, period = _inventory, 7
    elif kind == "tiles":
        evaluate, period = _blend, 1
    else:
        evaluate, period = _revise, 0

    program, tail, answers, memo = [], [], [], {}
    all_slots = (1 << len(initial)) - 1
    for at, drop, new in edits:
        # Each entry, newest first, holds the mask needed *before* the
        # stage and just the writes needed by the suffix following it.
        unchanged = len(program) - at - drop
        del tail[unchanged:]
        program[at:at + drop] = new
        live = tail[-1][0] if tail else all_slots
        if not live and answers:
            shift = len(new) - drop
            if not shift or (period and shift % period == 0):
                answers.append(answers[-1])
                continue

        while live and len(tail) < len(program):
            chosen = []
            inputs = 0
            for command in reversed(program[~len(tail)]):
                dst, src, _ = command
                flag = 1 << dst
                if live & flag:
                    live ^= flag
                    chosen.append(command)
                    for slot in src:
                        inputs |= 1 << slot
                    if not live:
                        break
            # Sources can only be supplied by strictly earlier stages.
            live |= inputs
            tail.append((live, chosen))

        state = list(initial)
        for index, (_, writes) in enumerate(reversed(tail), len(program) - len(tail)):
            before = state.copy() if len(writes) > 1 else state
            for dst, src, params in writes:
                state[dst] = evaluate(before, src, params, index, memo)
        answers.append(tuple(state))
        if len(memo) > 1024:
            memo.clear()
    return tuple(answers)
