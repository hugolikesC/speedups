"""One batch of district locker collection plans."""


def _cohorts(state, schedule, ticks):
    if ticks == 0:
        return state

    # Each old parcel contributes to exactly one new slot, including
    # returns. Only the rightmost column changes their combined total.
    period = len(schedule)
    cycles, extra = divmod(ticks, period)
    total = sum(state)
    for phase, matrix in enumerate(schedule):
        change = 0
        for row in matrix:
            change += row[-1]
        total += change * (cycles + (phase < extra))

    # At most one day's intake per age can still be waiting. Begin with
    # the initial cohorts that survive, then admit only surviving intakes.
    ages = len(state) - 1
    days = min(ages, ticks)
    waiting = list(state[:ages - days])
    for day in range(ticks - days, ticks):
        update = schedule[day % period]
        waiting.insert(0, update[0][-1])
        for age in range(1, len(waiting)):
            waiting[age] += update[age][-1]
    waiting.append(total - sum(waiting))
    return tuple(waiting)


def _rounds(nxt, cost, queries):
    # Stop zero leads the stable zone ordering. The first pass visits
    # every stop once, then the final edge starts the repeating suffix.
    size = len(nxt)
    route = [0] * size
    position = [0] * size
    before = [0] * size
    stop = elapsed = 0
    for i in range(size):
        route[i] = stop
        position[stop] = i
        before[i] = elapsed
        elapsed += cost[stop]
        stop = nxt[stop]
    entry = position[stop]
    period = size - entry
    duration = elapsed - before[entry]

    answers = []
    for start, ticks in queries:
        i = position[start]
        end = i + ticks
        seconds = -before[i]
        if end >= size:
            laps, offset = divmod(end - entry, period)
            end = entry + offset
            seconds += laps * duration
        answers.append((route[end], seconds + before[end]))
    return tuple(answers)


def solve(jobs):
    """Return results for the four fixed job schemas in input order."""
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            prices = data["prices"]
            first = prices[0][0]
            cents = 0
            for zone, banks, regular, bulky in data["visits"]:
                _, bank_fee, regular_fee, bulky_fee = prices[zone - first]
                cents += banks * bank_fee + regular * regular_fee + bulky * bulky_fee
            results.append(cents)
        elif kind == "ranges":
            n = data["n"]
            # The four gaps around three ordered times are symmetric.
            choices = n * (n + 1) * (n + 2) // 6
            gap = choices * (n - 1) // 4
            results.append(choices * data["callout"] + gap * (2 * data["storage"] + data["courier"]))
        elif kind == "step":
            results.append(_cohorts(*data))
        elif kind == "walk":
            results.append(_rounds(*data))
        else:
            raise ValueError("unknown job")
    return tuple(results)
