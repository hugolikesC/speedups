"""Exact batch reports for the boat depot schema."""

from itertools import accumulate


def _fleet(state, schedule, ticks):
    if ticks == 0:
        return state
    # Batch j was issued at tick t-j or already occupied slot j-t.
    # Recover ready stock by conservation while building the final tuple.
    size = len(state)
    period = len(schedule)
    a = schedule[(ticks - 1) % period][1][-1]
    ready = sum(state) - a
    if size == 2:
        return ready, a
    b = schedule[(ticks - 2) % period][1][-1] if ticks >= 2 else state[1]
    ready -= b
    if size == 3:
        return ready, a, b
    c = schedule[(ticks - 3) % period][1][-1] if ticks >= 3 else state[3 - ticks]
    ready -= c
    if size == 4:
        return ready, a, b, c
    d = schedule[(ticks - 4) % period][1][-1] if ticks >= 4 else state[4 - ticks]
    return ready - d, a, b, c, d


def _rides(nxt, cost, queries):
    circuit = nxt.index(0) + 1
    prefix = list(accumulate(cost[:circuit], initial=0)) if len(queries) > 2 else None
    answers = []
    for dock, steps in queries:
        elapsed = 0
        while dock >= circuit and steps:
            elapsed += cost[dock]
            dock = nxt[dock]
            steps -= 1
        if steps:
            laps, end = divmod(dock + steps, circuit)
            if prefix is not None:
                elapsed += laps * prefix[-1] + prefix[end] - prefix[dock]
            else:
                # The partial interval runs backwards when we crossed zero.
                if laps:
                    elapsed += laps * sum(cost[:circuit])
                if end < dock:
                    elapsed -= sum(cost[end:dock])
                else:
                    elapsed += sum(cost[dock:end])
            dock = end
        answers.append((dock, elapsed))
    return tuple(answers)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            tariffs = data["tariffs"]
            origin = tariffs[0][0]
            total = 0
            for model, boats, hours, members in data["orders"]:
                _, fee, hourly, rebate = tariffs[model - origin]
                total += boats * (fee + hours * hourly) - members * rebate
        elif kind == "ranges":
            # The four gaps around the three ordered slots are symmetric.
            n = data["n"]
            count = n * (n + 1) * (n + 2) // 6
            gap = count * (n - 1) // 4
            hourly, coach = data["hourly"], data["coach"]
            total = count * (data["fee"] + hourly + coach) + gap * (2 * hourly + coach)
        elif kind == "step":
            total = _fleet(*data)
        elif kind == "walk":
            total = _rides(*data)
        else:
            raise ValueError("unknown report")
        answers.append(total)
    return tuple(answers)
