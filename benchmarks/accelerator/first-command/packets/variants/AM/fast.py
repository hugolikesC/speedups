"""One-shot timetable totals for the scenic railway."""


def _connections(data):
    departures = data["trains"][::-1]
    total = 0
    for _, riders, ready, _ in data["buses"]:
        wait = 0
        for time, weight, _, _ in departures:
            if time <= ready:  # Equality contributes zero.
                break
            wait += weight * (time - ready)
        total += riders * wait
    return total


def _roster(state, phases, runs):
    if not runs:
        return state
    period = len(phases)
    laps, rem = divmod(runs, period)
    departure = state[0]
    for i, phase in enumerate(phases):
        departure += (laps + (i < rem)) * phase[0][-1]

    # Reconstruct only the surviving returns, newest first. Each run
    # increases the sum of ready times by its slack plus the circuit.
    circuit = phases[0][-2][-1]
    newest = departure - phases[rem - 1][0][-1] + circuit
    slack = state[-1] - runs * circuit + newest - state[-2]
    if len(state) == 3:
        return departure, newest, slack
    prior = newest - phases[(rem - 2) % period][0][-1] if runs > 1 else state[-2]
    slack += prior - state[-3]
    if len(state) == 4:
        return departure, prior, newest, slack
    oldest = prior - phases[(rem - 3) % period][0][-1] if runs > 2 else state[runs + 1]
    return departure, oldest, prior, newest, slack + oldest - state[1]


def _journeys(route, minutes, requests):
    # The first request always covers one full circuit from station zero.
    length = requests[0][1]
    lap = sum(minutes[:length])
    if len(requests) == 1:
        return ((0, lap),)
    answers = [(0, lap)]
    for start, hops in requests[1:]:
        if not hops:
            answers.append((start, 0))
            continue
        elapsed = 0
        if start >= length:
            elapsed = minutes[start]
            start = route[start]
            hops -= 1
        turns, stop = divmod(start + hops, length)
        # The signed interval between the two stations corrects whole laps.
        delta = sum(minutes[start:stop]) if start <= stop else -sum(minutes[stop:start])
        answers.append((stop, elapsed + turns * lap + delta))
    return tuple(answers)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "ranges":
            # Choose first, view+1 and last+1 from 0 through n.
            n, ride, extra = data["n"], data["ride"], data["extra"]
            twice_mean = n * (ride + data["dwell"] + extra) + 2 * (ride + data["photo"] - extra)
            result = (n * n - 1) * n * twice_mean // 12
        elif kind == "sum":
            result = _connections(data)
        elif kind == "step":
            result = _roster(*data)
        else:
            result = _journeys(*data)
        answers.append(result)
    return tuple(answers)
