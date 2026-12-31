"""One-shot calculations for the four records archive job formats."""


def _pull_time(pulls, racks):
    # Every rack with the same code contributes to each matching pull.
    access = [0] * 6
    folders = [0] * 6
    boxes = [0] * 6
    for code, seconds, folder, box in racks:
        access[code] += seconds
        folders[code] += folder
        boxes[code] += box

    total = 0
    for code, times, nf, nb in pulls:
        total += times * (access[code] + nf * folders[code] + nb * boxes[code])
    return total


def _circulation(state, schedule, hours):
    if not hours:
        return state
    delay = len(state) - 2
    cycles, phase = divmod(hours, len(schedule))
    loans = [matrix[-2][-1] for matrix in schedule]
    extra = loans[:phase] if phase else ()
    issued = cycles * sum(loans) + sum(extra)

    # Stock is conserved. Usage plus remaining box-hours grows by
    # delay for each box issued. Unroll the one to three due buckets.
    available = state[0]
    usage = state[-1] + delay * issued
    if delay == 1:
        a = loans[phase - 1]
        da = state[1] - a
        return available + da, a, usage + da

    # Once the initial loans clear, only the last two or three batches
    # matter. At most three whole periods always cover that suffix.
    if hours < delay:
        tail = list(state[1:-1]) + loans * cycles
    else:
        tail = loans * delay
    tail.extend(extra)
    a = tail[-delay]
    da = state[1] - a
    b = tail[1 - delay]
    db = state[2] - b
    if delay == 2:
        return available + da + db, a, b, usage + da + 2 * db
    c = tail[-1]
    dc = state[3] - c
    return available + da + db + dc, a, b, c, usage + da + 2 * db + 3 * dc


def _follow(nxt, cost, queries):
    answers = []
    for label, limit in queries:
        elapsed = 0
        while limit:
            charge = cost[label]
            if not charge:  # Only current labels have zero-cost self-loops.
                break
            elapsed += charge
            label = nxt[label]
            limit -= 1
        answers.append((label, elapsed))
    return tuple(answers)


def solve(jobs):
    """Return results in input order for the fixed archive formulas."""
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            value = _pull_time(data["pulls"], data["racks"])
        elif kind == "ranges":
            n = data["n"]
            spans = n * (n + 1) // 2
            value = spans * (3 * data["setup"] + (n - 1) * data["stride"]
                             + (n + 2) * data["scan"]) // 3
        elif kind == "step":
            value = _circulation(*data)
        elif kind == "walk":
            value = _follow(*data)
        else:
            raise ValueError("Unknown archive job")
        answers.append(value)
    return tuple(answers)
