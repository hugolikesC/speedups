"""A one-change journey planner for six feeder and six onward rail lines."""
from bisect import bisect_left
from random import Random


_STARTS = (360, 380, 400, 420, 440, 460)  # Minutes after midnight.
_TRAINS = 144  # Twelve slots on each of twelve lines.
_WALK = 288    # Start of the 6 by 6 transfer matrix in the inputs.

# Questions start with one arrival per train. Then come 36 feeder choices
# and three blocks of 216 origin/window/destination answers.
_FEEDER = 144
_CONNECT = 180
_ARRIVE = 396
_SPARE = 612
_COUNT = 828


def _first(line, ready, read, ask):
    best = None
    for train in range(12 * line, 12 * line + 12):
        departure = read(train)
        if departure is not None and departure >= ready:
            key = (ask(train), departure, train)
            if best is None or key < best:
                best = key
    return None if best is None else best[2]


def _compute(q, read, ask):
    if q < _FEEDER:
        departure = read(q)
        return None if departure is None else departure + read(_TRAINS + q)
    if q < _CONNECT:
        origin, window = divmod(q - _FEEDER, 6)
        return _first(origin, _STARTS[window], read, ask)

    field, trip = divmod(q - _CONNECT, 216)
    row, destination = divmod(trip, 6)
    walk = _WALK + 6 * (row // 6) + destination
    if field == 0:
        feeder = ask(_FEEDER + row)
        if feeder is None:
            return None
        minutes = read(walk)
        if minutes is None:
            return None
        return _first(6 + destination, ask(feeder) + minutes, read, ask)
    connection = ask(_CONNECT + trip)
    if connection is None:
        return None
    if field == 1:
        return ask(connection)
    feeder = ask(_FEEDER + row)
    return read(connection) - ask(feeder) - read(walk)


class _Planner:
    """Index active trains by departure. Cache all three fields per journey."""

    def __init__(self, initial):
        self.data = list(initial)
        self._reset()

    def _reset(self):
        data = self.data
        # None is a valid answer. Ellipsis marks an unanswered question.
        self.answers = [None if dep is None else dep + data[_TRAINS + t]
                        for t, dep in enumerate(data[:_TRAINS])]
        self.answers.extend([Ellipsis] * (_COUNT - _FEEDER))
        self.lines = [None] * 12

    def _select(self, line, ready):
        index = self.lines[line]
        if index is None:
            data, arrivals = self.data, self.answers
            start = 12 * line
            trips = sorted((data[t], t) for t in range(start, start + 12)
                           if data[t] is not None)
            times = [dep for dep, _ in trips]
            choices = [None] * (len(trips) + 1)
            best = None
            for i in range(len(trips) - 1, -1, -1):
                train = trips[i][1]
                # On equal arrivals the earlier pair (departure, ID) wins.
                if best is None or arrivals[train] <= arrivals[best]:
                    best = train
                choices[i] = best
            index = self.lines[line] = times, choices
        times, choices = index
        return choices[bisect_left(times, ready)]

    def _edit(self, slot, value):
        data, answers = self.data, self.answers
        if data[slot] == value:
            return
        data[slot] = value
        if slot >= _WALK:
            # One origin/destination pair across all six windows.
            origin, dest = divmod(slot - _WALK, 6)
            for base in (_CONNECT, _ARRIVE, _SPARE):
                first = base + 36 * origin + dest
                answers[first:first + 36:6] = [Ellipsis] * 6
            return

        train = slot % _TRAINS
        dep = data[train]
        if dep is None and slot >= _TRAINS:
            return  # The saved ride time takes effect on reinstatement.
        answers[train] = None if dep is None else dep + data[_TRAINS + train]
        line = train // 12
        self.lines[line] = None
        if line < 6:
            # All windows and destinations reached from this feeder line.
            first = _FEEDER + line * 6
            answers[first:first + 6] = [Ellipsis] * 6
            for base in (_CONNECT, _ARRIVE, _SPARE):
                first = base + 36 * line
                answers[first:first + 36] = [Ellipsis] * 36
        else:
            # The same destination column in all three answer blocks.
            answers[_CONNECT + line - 6::6] = [Ellipsis] * 108

    def _fill(self, q):
        answers, data = self.answers, self.data
        if q < _CONNECT:
            row = q - _FEEDER
        else:
            trip = (q - _CONNECT) % 216
            row, dest = divmod(trip, 6)
        origin, window = divmod(row, 6)
        feeder = answers[_FEEDER + row]
        if feeder is Ellipsis:
            feeder = answers[_FEEDER + row] = self._select(origin, _STARTS[window])
        if q < _CONNECT:
            return
        walk = data[_WALK + 6 * origin + dest]
        connection = arrival = spare = None
        if feeder is not None and walk is not None:
            ready = answers[feeder] + walk
            connection = self._select(6 + dest, ready)
            if connection is not None:
                arrival = answers[connection]
                spare = data[connection] - ready
        answers[_CONNECT + trip] = connection
        answers[_ARRIVE + trip] = arrival
        answers[_SPARE + trip] = spare

    def apply(self, edits, requests):
        if len(edits) >= 8:
            # Eight line invalidations can touch more slots than a full reset.
            for i, value in edits.items():
                self.data[i] = value
            self._reset()
        else:
            for i, value in edits.items():
                self._edit(i, value)
        answers = self.answers
        result = []
        for q in requests:
            if answers[q] is Ellipsis:
                self._fill(q)
            result.append(answers[q])
        return tuple(result)


def special(initial, count, compute):
    """Use only the input slots. The question layout and routing rules are fixed."""
    return _Planner(initial)


def _schedule(pick):
    departures, rides = [], []
    for line in range(12):
        first = 350 + 2 * (line % 3) if line < 6 else 380 + line % 6
        headway = 10 if line < 6 else 11
        for slot in range(12):
            dep = first + headway * slot + pick(14)
            # The final slot starts active but a later update may cancel it.
            departures.append(None if slot < 11 and pick(32) == 0 else dep)
            local_stops = 0 if slot % 3 == 0 else 14
            rides.append(18 + 3 * (line % 6) + local_stops + pick(9))
    return departures + rides + [3 + pick(10) for _ in range(36)]


def _board(row):
    page = [_FEEDER + row]
    for trip in range(row * 6, row * 6 + 6):
        page.extend((_CONNECT + trip, _ARRIVE + trip, _SPARE + trip))
    return page


def _next(data, line, threshold):
    # Target a nearby departure for an edit. A later express may be faster.
    # Use the final slot if the reference time is beyond the horizon.
    start = 12 * line
    options = ((data[i], i) for i in range(start, start + 12)
               if data[i] is not None and data[i] >= threshold)
    return min(options, default=(0, start + 11))[1]


def cases(seed: int) -> dict[str, tuple]:
    unit = Random(seed).random

    def pick(n):
        return int(unit() * n)

    current = _schedule(pick)
    initial, frames = tuple(current), []

    def publish(edits, page):
        for i, v in edits.items():
            current[i] = v
        frames.append((edits, tuple(page)))

    for session in range(15):
        # Load a different morning, then make five smaller forecast updates.
        schedule = _schedule(pick) if session else current
        snapshot = {i: x for i, x in enumerate(schedule) if x != current[i]}
        origin, dest, band = pick(6), pick(6), pick(5)
        row = 6 * origin + band
        focus = 6 * row + dest
        detail = (_ARRIVE + focus, _SPARE + focus, _CONNECT + focus)
        overview = [q for o in range(6) for q in _board(6 * o + band)]
        publish(snapshot, overview)

        feeder = _next(current, origin, _STARTS[band])
        nearby = [q for w in range(band, band + 2) for q in _board(6 * origin + w)]
        publish({feeder: current[feeder] + 2 + pick(11)}, nearby + [feeder, *detail])

        gate = _WALK + origin * 6 + dest
        walk = current[gate]
        ready = current[feeder] + current[_TRAINS + feeder] + walk
        train = _next(current, 6 + dest, ready)
        original = current[train]
        new_time = None if session % 2 == 0 else original + 4 + pick(8)
        corridor = [base + i for i in range(dest, 216, 6)
                    for base in (_ARRIVE, _CONNECT, _SPARE)]
        publish({train: new_time}, [train, *corridor])

        # Platform changes sometimes arrive with no open passenger page.
        restricted = None if session % 3 == 0 else walk + 5
        publish({gate: restricted}, () if session % 3 == 0 else _board(row))
        forecasts = [_ARRIVE + 6 * r + d for r in range(36) if r % 6 in (band, band + 1)
                     for d in range(6)]
        publish({_TRAINS + train: current[_TRAINS + train] + 1 + pick(6)},
                [*forecasts, *detail])
        publish({train: original + pick(4), gate: walk}, [*detail, *reversed(overview)])
    return {"morning-train-connections": (initial, _COUNT, _compute, frames)}
