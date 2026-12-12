"""Proposed tote assignments for a warehouse fleet at a wave handoff."""
from operator import itemgetter
from random import Random


# Inputs start with four fields per robot, followed by five per station.
_ROBOTS = 48
_STATIONS = 8
_QUEUES = 4 * _ROBOTS

# The first question per robot returns its eligible station or None.
_MASK = _ROBOTS
_SIZE = _MASK + _STATIONS
_WORK = _SIZE + _STATIONS
_BASE = _WORK + _STATIONS
_EXTRA = _BASE + _STATIONS
_LEFT = _EXTRA + _STATIONS
_RANK = _LEFT + _STATIONS
_TAKE = _RANK + _ROBOTS
_FIRST = _TAKE + _ROBOTS
_TOTALS = _FIRST + _ROBOTS


def _compute(q, read, ask):
    if q < _MASK:
        pos = 4 * q
        if read(pos + 1) != "ready" or read(pos + 2) < read(pos + 3):
            return None
        return read(pos)

    if q < _RANK:
        layer, station = divmod(q - _MASK, _STATIONS)
        pos = _QUEUES + 5 * station
        if layer == 0:
            return sum(1 << r for r in range(_ROBOTS) if ask(r) == station)
        if layer == 1:
            return ask(_MASK + station).bit_count()
        if layer == 2:
            if read(pos + 4) == "paused":
                return 0
            return min(read(pos + 1), ask(_SIZE + station) * read(pos + 2))
        if layer == 5:
            return read(pos + 1) - ask(_WORK + station)
        size = ask(_SIZE + station)
        if size == 0:
            return 0
        work = ask(_WORK + station)
        return work // size if layer == 3 else work % size

    if q < _TOTALS:
        layer, robot = divmod(q - _RANK, _ROBOTS)
        station = ask(robot)
        if station is None:
            return None
        pos = _QUEUES + 5 * station
        if layer == 0:
            bits = ask(_MASK + station)
            cursor = read(pos + 3)
            before_robot = (bits & ((1 << robot) - 1)).bit_count()
            before_cursor = (bits & ((1 << cursor) - 1)).bit_count()
            return (before_robot - before_cursor) % ask(_SIZE + station)
        if layer == 1:
            base = ask(_BASE + station)
            extra = ask(_EXTRA + station)
            return base + 1 if extra and ask(_RANK + robot) < extra else base
        if not ask(_TAKE + robot):
            return None
        rank = ask(_RANK + robot)
        offset = rank * ask(_BASE + station) + min(rank, ask(_EXTRA + station))
        return read(pos) + offset

    start = (_SIZE, _WORK, _LEFT)[q - _TOTALS]
    return sum(ask(start + i) for i in range(_STATIONS))


class _Dispatch:
    """Keep eligible membership masks and update only affected stations."""

    def __init__(self, initial, count):
        self.data = list(initial)
        self.answers = [None] * count
        self.answers[_MASK:_SIZE] = [0] * _STATIONS
        self.dirty = set(range(_STATIONS))
        for robot in range(_ROBOTS):
            self._move(robot)
        self.page = ()
        self.reply = None

    def _move(self, robot):
        a = self.answers
        pos = 4 * robot
        station, state, battery, reserve = self.data[pos:pos + 4]
        new = station if state == "ready" and battery >= reserve else None
        old = a[robot]
        if old == new:
            return
        a[robot] = new
        if old is not None:
            a[_MASK + old] &= ~(1 << robot)
            self.dirty.add(old)
        if new is not None:
            a[_MASK + new] |= 1 << robot
            self.dirty.add(new)
        else:
            a[_RANK + robot] = a[_TAKE + robot] = a[_FIRST + robot] = None

    def _allocate(self, station):
        a = self.answers
        pos = _QUEUES + 5 * station
        front, pending, cap, cursor, gate = self.data[pos:pos + 5]
        members = a[_MASK + station]
        size = members.bit_count()
        work = min(pending, cap * size) if gate == "open" else 0
        base, extra = divmod(work, size) if size else (0, 0)
        a[_SIZE + station] = size
        a[_WORK + station] = work
        a[_BASE + station] = base
        a[_EXTRA + station] = extra
        a[_LEFT + station] = pending - work

        # Enumerate members from the cursor through the end, then wrap.
        below = members & ((1 << cursor) - 1)
        rank = 0
        for bits in (members ^ below, below):
            while bits:
                robot = (bits & -bits).bit_length() - 1
                bits &= bits - 1
                take = base + 1 if rank < extra else base
                a[_RANK + robot] = rank
                a[_TAKE + robot] = take
                a[_FIRST + robot] = front if take else None
                front += take
                rank += 1

    def apply(self, edits, requests):
        if edits:
            touched = set()
            data = self.data
            for i, v in edits.items():
                if data[i] != v:
                    data[i] = v
                    if i < _QUEUES:
                        touched.add(i // 4)
                    else:
                        self.dirty.add((i - _QUEUES) // 5)
            for robot in touched:
                self._move(robot)  # resolve membership after the whole batch
            if self.dirty:
                self.reply = None
        if not requests:
            return ()

        a = self.answers
        if self.dirty:
            for station in self.dirty:
                self._allocate(station)
            self.dirty.clear()
            a[_TOTALS] = sum(a[_SIZE:_WORK])
            a[_TOTALS + 1] = sum(a[_WORK:_BASE])
            a[_TOTALS + 2] = sum(a[_LEFT:_RANK])
        if len(requests) == 1:
            return (a[requests[0]],)
        if requests != self.page:
            self.page = requests
            self.pick = itemgetter(*requests)
            self.reply = None
        if self.reply is None:
            self.reply = self.pick(a)
        return self.reply


def special(initial, count, compute):
    """Construct a fresh allocator for this schema, without calling compute."""
    return _Dispatch(initial, count)


def _page(data, station, neighbor, pin, overview):
    if overview:
        return (*range(_TOTALS, _TOTALS + 3), *range(_MASK, _RANK),
                *range(_TAKE, _TOTALS))
    questions = [col + s for s in (station, neighbor)
                 for col in (_MASK, _SIZE, _WORK, _LEFT)]
    for r in range(_ROBOTS):
        if data[4 * r] in (station, neighbor):
            questions.extend((r, _TAKE + r, _FIRST + r))
    questions.extend((_RANK + pin, _TAKE + pin, _FIRST + pin))
    return tuple(questions)


def _outbound(data, station):
    """Commit the first active robot's proposed batch after the transfer."""
    pos = _QUEUES + 5 * station
    front, pending, cap, cursor, gate = data[pos:pos + 5]
    eligible = [r for r in range(_ROBOTS) if data[4 * r] == station
                and data[4 * r + 1] == "ready" and data[4 * r + 2] >= data[4 * r + 3]]
    if not eligible or not pending or gate == "paused":
        return {}
    first = min(eligible, key=lambda r: (r - cursor) % _ROBOTS)
    sent = min(cap, (pending + len(eligible) - 1) // len(eligible))
    return {4 * first + 1: "busy", pos: front + sent, pos + 1: pending - sent,
            pos + 3: (first + 1) % _ROBOTS}


def _sample(seed):
    rng = Random(seed)
    data = []
    for r in range(_ROBOTS):
        mode = "ready" if r < 32 else "busy" if r < 40 else "charging"
        battery = rng.randrange(40, 101) if r < 40 else rng.randrange(8, 19)
        data.extend((r % _STATIONS, mode, battery, rng.randrange(20, 36)))
    for _ in range(_STATIONS):
        data.extend((rng.randrange(1000, 9000), rng.randrange(5, 30),
                     rng.randrange(3, 9), rng.randrange(_ROBOTS), "open"))
    initial = tuple(data)
    frames = []
    for station in range(_STATIONS):
        neighbor = (station + 1) % _STATIONS
        pos = _QUEUES + 5 * station
        local = [r for r in range(_ROBOTS) if data[4 * r] == station]
        ready = [r for r in local if data[4 * r + 1] == "ready"]
        pin, mover = rng.sample(ready, 2)
        spare = next(r for r in local if data[4 * r + 1] == "charging")
        for tick in range(16):
            edits = {}
            if tick < 8:  # quiet monitoring, with occasional battery telemetry
                if rng.randrange(2):
                    i = 4 * rng.randrange(_ROBOTS) + 2
                    edits[i] = max(0, min(100, data[i] + rng.choice((-1, 1))))
            elif tick == 8:
                edits = {4 * mover: neighbor, 4 * mover + 3: rng.randrange(20, 36)}
            elif tick == 9:
                edits = _outbound(data, station)
            elif tick == 10:
                edits[pos + 4] = "paused"
            elif tick == 11:  # new totes staged with the display asleep
                edits[pos + 1] = data[pos + 1] + rng.randrange(4, 15)
                edits[pos + 2] = rng.randrange(3, 9)
            elif tick == 12:
                edits = {pos + 4: "open", 4 * spare + 1: "ready",
                         4 * spare + 2: data[4 * spare + 3] - 1}
            elif tick == 13:
                edits[4 * spare + 2] = data[4 * spare + 3]  # reserve reached
                other = _QUEUES + 5 * neighbor + 1
                edits[other] = data[other] + rng.randrange(2, 9)
            for i, v in edits.items():
                data[i] = v
            page = () if tick == 11 else _page(data, station, neighbor, pin, tick == 15)
            frames.append((edits, page))
    return initial, _TOTALS + 3, _compute, frames


def cases(seed: int) -> dict[str, tuple]:
    return {"tote-dispatch": _sample(seed)}
