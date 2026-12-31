"""Four timetable checks for a scenic railway and its feeder shuttles."""

TRANSFERS = "sum(bus[1] * train[1] * (train[0] - bus[2]) for bus in buses for train in trains if bus[2] <= train[0])"
EXCURSIONS = "sum((last - first + 1) * ride + (last - first) * dwell + photo + view * extra for last in range(n) for view in range(last) for first in range(view + 1))"


def _dispatch(fleet, gap, circuit):
    # Next departure, ready times in rotation order and cumulative slack.
    d = fleet + 2
    clock = (1,) + (0,) * (d - 1)
    advance = tuple(
        tuple(int(col == row + 1) for col in range(d)) + (0,)
        for row in range(1, fleet)
    )
    slack = (1, -1) + (0,) * (fleet - 1) + (1, 0)
    return (clock + (gap,),) + advance + (clock + (circuit,), slack)


def generate(seed, count):
    """Return related groups of four checks in varying order."""
    if not 0 <= count <= 128:
        raise ValueError("unsupported job count")
    mask = (1 << 64) - 1
    state = seed & mask

    def pick(width):
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & mask
        return (state * width) >> 64

    jobs = []
    while len(jobs) < count:
        legs = 1 + pick(18)
        ride = 4 + pick(7)
        dwell = 1 + pick(3)
        options = dict(n=legs, ride=ride, dwell=dwell, photo=3 + pick(8), extra=1 + pick(2))

        # Departures visit the summit and reverse direction. Each edge
        # includes the station wait before the next departure.
        minutes = [ride + dwell] * (legs - 1) + [ride + 8 + pick(10)]
        for i in range(legs):
            pause = dwell if i + 1 < legs else 9 + pick(12)
            minutes.append(ride - pick(3) + pause)
        circuit = sum(minutes)
        route = list(range(1, 2 * legs)) + [0]
        # Extra starting locations are sidings at either terminus.
        for _ in range(pick(5)):
            route.append(legs if pick(2) else 0)
            minutes.append(2 + pick(9))
        requests = [(0, 2 * legs)]
        for _ in range(pick(16)):
            start = pick(len(route))
            hops = pick(201) if pick(4) == 0 else pick(2 * legs + 2)
            requests.append((start, hops))
        walks = (tuple(route), tuple(minutes), tuple(requests))

        fleet = 1 + pick(3)
        headway = (circuit + fleet - 1) // fleet
        gaps = tuple(max(10, headway + pick(17) - 5) for _ in range(1 + pick(4)))
        opening = 35 + pick(36)
        ready = tuple(opening + i * headway - pick(20) for i in range(fleet))
        initial = (opening,) + ready + (0,)
        roster = tuple(_dispatch(fleet, gap, circuit) for gap in gaps)

        trains = []
        departure = opening
        for run in range(3 + pick(16)):
            if departure > 750:
                break
            trains.append((departure, 1 + pick(7), 1 + run % fleet, departure + circuit))
            departure += gaps[run % len(gaps)]
        buses = []
        for service in range(1 + pick(18)):
            target = trains[pick(len(trains))][0]
            walk = 2 + pick(7)
            lead = 1 + pick(17) if service == 0 else pick(34) - 9
            available = target - lead
            buses.append((available - walk, 1 + pick(16), available, service + 1))
        connections = {"buses": tuple(buses), "trains": tuple(trains)}
        runs = pick(121) if pick(3) == 0 else len(trains) + pick(5)

        group = [
            ("sum", TRANSFERS, connections),
            ("ranges", EXCURSIONS, options),
            ("step", "", (initial, roster, runs)),
            ("walk", "", walks),
        ]
        for j in (3, 2, 1):
            k = pick(j + 1)
            group[j], group[k] = group[k], group[j]
        jobs.extend(group)
    return tuple(jobs[:count])


def direct(kind, source, data):
    """Run one check on its generated tables, ranges or timetable."""
    if kind == "sum":
        buses, trains = data["buses"], data["trains"]
        return sum(
            bus[1] * train[1] * (train[0] - bus[2])
            for bus in buses for train in trains if bus[2] <= train[0]
        )
    if kind == "ranges":
        n, ride, dwell = data["n"], data["ride"], data["dwell"]
        photo, extra = data["photo"], data["extra"]
        return sum(
            (last - first + 1) * ride + (last - first) * dwell + photo + view * extra
            for last in range(n) for view in range(last) for first in range(view + 1)
        )
    if kind == "step":
        state, roster, ticks = data
        for i in range(ticks):
            phase = roster[i % len(roster)]
            departure = state[0]
            following = departure + phase[0][-1]
            next_ready = departure + phase[-2][-1]
            slack = state[-1] + departure - state[1]
            state = (following,) + state[2:-1] + (next_ready, slack)
        return state
    if kind == "walk":
        route, minutes, requests = data
        replies = []
        for station, hops in requests:
            elapsed = 0
            for _ in range(hops):
                elapsed += minutes[station]
                station = route[station]
            replies.append((station, elapsed))
        return tuple(replies)
    raise ValueError("unknown job kind")
