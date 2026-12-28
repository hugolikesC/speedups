"""Python controls and a separate reference. The ordered answers use exact integers."""
from functools import reduce


def reference(table, histories):
    def apply(s, event):
        return table[event][s]
    return tuple(reduce(apply, events, initial) for initial, events in histories)


def forward(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def _prefix(table, resets, state, events, end):
    pos = -1
    if len(resets) == 1:
        pos = events.rfind(resets[0], 0, end)
    elif resets:
        for i in range(end - 1, -1, -1):
            if events[i] in resets:
                pos = i
                break
    if pos >= 0:
        state = table[events[pos]][0]
    for event in events[pos+1:end]:
        state = table[event][state]
    return state


def translated(table, histories):
    """Exact suffix composition via bytes.translate, with reset-aware fallback."""
    width = len(table[0])
    resets = bytes(i for i, row in enumerate(table) if row.count(row[0]) == width)
    answers = []
    miss = pause = 0
    for state, events in histories:
        n = len(events)
        budget = min(128, n // 16)
        if not budget or pause:
            answers.append(_prefix(table, resets, state, events, n))
            if budget:
                pause -= 1
            continue
        image = table[events[-1]]
        for depth in range(1, budget + 1):
            if image[0] == image[-1] and image.count(image[0]) == width:
                answers.append(image[0])
                miss = 0
                break
            if depth < budget:
                previous = table[events[-1-depth]]
                image = previous.translate(image.ljust(256, b"\0"))
        else:
            state = _prefix(table, resets, state, events, n - budget)
            answers.append(image[state])
            miss += 1
            if miss == 2:
                miss, pause = 0, 6
    return tuple(answers)


def verify(got, expected):
    if (type(got) is not tuple or len(got) != len(expected) or
            any(type(v) is not int for v in got) or got != expected):
        raise ValueError("wrong complete answer, order, length or type")


def counts(c, token, table, histories, expected):
    """Cross-check every counted run, including exact independent reset counts."""
    n = sum(len(p) for _, p in histories)
    resets = {e for e, row in enumerate(table) if len(set(row)) == 1}
    after = hits = 0
    for _, p in histories:
        for event in reversed(p):
            if event in resets:
                hits += 1
                break
            after += 1
    methods = {}
    for i, name in enumerate(("Direct", "Reset", "Converge")):
        got, stats = c.account(token, i)
        verify(got, expected)
        methods[name] = stats
    d, r, f = methods.values()
    if not (d["forward"] == n and r["forward"] == after and r["reset_hits"] == hits
            and r["reset_span"] == (after + hits if resets else 0)
            and f["forward"] <= n and f["reset_span"] <= n
            and f["tested"] <= len(table) and f["layers"] * len(table[0]) <= 2 * n
            and f["steps"] <= 2 * n
            and f["reset_hits"] + f["map_hits"] + f["mono_hits"] <= len(histories)):
        raise ValueError("invalid work counters")
    return methods
