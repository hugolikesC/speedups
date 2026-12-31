"""First-call calculations for theatre prop changes."""


def _stock(state, schedule, ticks):
    if ticks <= len(schedule):
        for matrix in schedule[:ticks]:
            state = [state[row.index(1)] + row[-1] for row in matrix]
        return tuple(state)

    # A code is 8 * signed adjustment + source station, with station < 5.
    rounds, tail = divmod(ticks, len(schedule))
    prefix = full = range(len(state))
    for i, matrix in enumerate(schedule, 1):
        full = [full[row.index(1)] + 8 * row[-1] for row in matrix]
        if i == tail:
            prefix = full
    # The shorter prefix cannot alias this last list. Reuse it in place.
    # Adding jump[j] substitutes one full period for source j.
    jump = full
    for j in range(len(jump)):
        jump[j] -= j
    final = []
    for code in prefix:
        delta = jump[code & 7]
        if delta & 7:
            length = 1
            while delta & 7:
                delta += jump[(code + delta) & 7]
                length += 1
            laps, extra = divmod(rounds, length)
            code += laps * delta
            while extra:
                code += jump[code & 7]
                extra -= 1
        else:
            code += rounds * delta
        final.append(state[code & 7] + (code >> 3))
    return tuple(final)


def _walk(nxt, cost, queries):
    # Only the retake circuit needs cumulative times. Walk any lead-in
    # directly, including cues skipped by the recurring performance.
    index = [-1] * len(nxt)
    circuit = []
    elapsed = [0]
    pos = nxt[-1]
    while index[pos] < 0:
        index[pos] = len(circuit)
        circuit.append(pos)
        elapsed.append(elapsed[-1] + cost[pos])
        pos = nxt[pos]
    period = len(circuit)
    total = elapsed[-1]
    results = []
    for pos, steps in queries:
        delay = 0
        while steps and index[pos] < 0:
            delay += cost[pos]
            pos = nxt[pos]
            steps -= 1
        if steps:
            start = index[pos]
            laps, end = divmod(start + steps, period)
            delay += laps * total + elapsed[end] - elapsed[start]
            pos = circuit[end]
        results.append((pos, delay))
    return tuple(results)


def solve(jobs):
    replies = []
    for kind, _, data in jobs:
        if kind == "ranges":
            n = data["n"]
            spans = n * (n + 1) // 2
            answer = spans * data["reset"] + spans * (n + 2) // 3 * data["change"]
        elif kind == "sum":
            props = data["props"]
            answer = 0
            if len(props) <= 2:
                # With at least two carts, these rows are already indexed.
                for cart, repeats, out, back in data["cues"]:
                    _, units, strike, place = props[cart]
                    answer += units * repeats * (strike + place + out + back)
            else:
                count = [0] * 5
                work = [0] * 5
                for cart, units, strike, place in props:
                    count[cart] += units
                    work[cart] += units * (strike + place)
                for cart, repeats, out, back in data["cues"]:
                    answer += repeats * (work[cart] + (out + back) * count[cart])
        elif kind == "step":
            answer = _stock(*data)
        else:
            answer = _walk(*data)
        replies.append(answer)
    return tuple(replies)
