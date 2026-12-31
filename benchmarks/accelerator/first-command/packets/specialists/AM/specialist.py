"""Batch calculations for the fixed scenic railway planning formulas."""

from itertools import accumulate


def _transfers(data):
    waiting = sorted(data["buses"], key=lambda bus: bus[2], reverse=True)
    people = arrivals = total = 0
    for departure, frequency, _, _ in data["trains"]:
        while waiting and waiting[-1][2] <= departure:
            _, size, time, _ = waiting.pop()
            people += size
            arrivals += size * time
        total += frequency * (departure * people - arrivals)
    return total


def _excursions(data):
    n = data["n"]
    # There are (n+1)*n*(n-1)/6 triples. Twice the mean length in legs
    # is n+2, twice the mean dwell count is n and twice the mean view is n-2.
    twice = ((n + 2) * data["ride"] + n * data["dwell"]
             + 2 * data["photo"] + (n - 2) * data["extra"])
    return (n - 1) * n * (n + 1) * twice // 12


def _dispatch(state, roster, ticks):
    if not ticks:
        return state
    fleet = len(state) - 2
    circuit = roster[0][-2][-1]
    period = len(roster)
    departure = state[0]
    # Only the last fleet departures can survive in the ready queue.
    skipped = max(0, ticks - fleet)
    if skipped:
        cycles, tail = divmod(skipped, period)
        for phase, matrix in enumerate(roster):
            departure += (cycles + (phase < tail)) * matrix[0][-1]
    ready = list(state[ticks + 1:-1])
    for index in range(skipped, ticks):
        ready.append(departure + circuit)
        departure += roster[index % period][0][-1]
    # Every replacement increases the queue sum by that run's slack plus
    # the circuit length, even if the departing train was scheduled too early.
    slack = state[-1] + sum(ready) - sum(state[1:-1]) - ticks * circuit
    return (departure, *ready, slack)


def _walk(route, minutes, requests):
    length = route.index(0) + 1
    prefix = tuple(accumulate(minutes, initial=0))
    circuit = prefix[length]
    results = []
    for start, hops in requests:
        approach = 0
        if start >= length:
            if not hops:
                results.append((start, 0))
                continue
            approach = minutes[start]
            start = route[start]
            hops -= 1
        turns, stop = divmod(start + hops, length)
        elapsed = approach + turns * circuit + prefix[stop] - prefix[start]
        results.append((stop, elapsed))
    return tuple(results)


def solve(jobs):
    results = []
    append = results.append
    for kind, _, data in jobs:
        if kind == "sum":
            append(_transfers(data))
        elif kind == "ranges":
            append(_excursions(data))
        elif kind == "step":
            append(_dispatch(*data))
        elif kind == "walk":
            append(_walk(*data))
        else:
            raise ValueError("unknown railway job")
    return tuple(results)
