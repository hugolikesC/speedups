"""A live timetable board with editable forecasts and occasional diversions."""
from operator import itemgetter
from random import Random


_LINES = 32
_RUNS = 16
_STOPS = 12
_ROW = 1 + 2 * _STOPS
_INPUT = 2 * _LINES  # Two controls per line precede the trip rows.


def _compute(q, read, ask):
    if q < _LINES:
        # The line banner shows bypass travel time, or None for regular service.
        return read(2 * q + 1) if read(2 * q) else None

    trip, col = divmod(q - _LINES, _ROW)
    base = _INPUT + trip * _ROW
    if col == 0:
        return read(base)  # A suspended trip has no departure.
    if col > _STOPS:
        at = ask(q - _STOPS)
        return None if at is None else at - read(base + col - _STOPS)

    # A diversion omits stop 6 and goes directly from 5 to 7.
    via = ask(trip // _RUNS) if col in (6, 7) else None
    if via is not None and col == 6:
        return None
    prev = ask(q - 2 if via is not None else q - 1)
    if prev is None:
        return None
    travel = via if via is not None else read(base + _STOPS + col)
    return max(read(base + col), prev + travel)


def _initial(pick):
    controls, trips = [], []
    for line in range(_LINES):
        legs = [pick(110, 270) for _ in range(_STOPS)]
        controls.extend((int(line % 8 == 3), legs[5] + legs[6] + pick(20, 100)))
        first = 7 * 3600 + pick(0, 450)
        for run in range(_RUNS):
            due = first + run * 480
            trips.append(due + pick(0, 150))
            for travel in legs:
                due += travel
                trips.append(due)
            trips.extend(travel + pick(-40, 35) for travel in legs)
    return tuple(controls + trips)


def _pages(initial, pick):
    live = list(initial)
    # Two time bands, each with sixteen adjacent pairs of lines.
    for band in (0, 8):
        for left in range(0, _LINES, 2):
            lines = (left, left + 1)
            trips = [line * _RUNS + run for run in range(band, band + 8) for line in lines]
            focus = pick(1, len(trips) - 2)
            pinned = _LINES + trips[focus] * _ROW
            origin = _INPUT + trips[focus] * _ROW
            control = 2 * lines[(left // 2) % 2]

            for tick, first in enumerate((1, 5, 5, 9)):
                # Revise link estimates for the vehicle in focus and its neighbors.
                edits = {}
                for trip in trips[focus - 1:focus + 2]:
                    slot = _INPUT + trip * _ROW + _STOPS + pick(first, first + 3)
                    edits[slot] = max(40, live[slot] + pick(-35, 55))
                edits[origin] = initial[origin] + pick(0, 120)
                if tick == 0:
                    edits[control + 1] = live[control + 1] + pick(-25, 45)
                if tick == 2 and left % 6 == 0:
                    edits[control] = 1 - live[control]
                if left % 8 == 2 and tick in (1, 2):
                    edits[origin] = None
                for slot, value in edits.items():
                    live[slot] = value

                # Four visible stops plus the complete pinned trip, including repeats.
                requests = list(lines)
                for stop in range(first, first + 4):
                    for trip in trips:
                        q = _LINES + trip * _ROW + stop
                        requests.extend((q, q + _STOPS))
                requests.extend(range(pinned, pinned + _ROW))
                yield edits, tuple(requests)


def cases(seed: int):
    rng = Random(seed)

    def pick(low, high):
        return low + int(rng.random() * (high - low + 1))

    initial = _initial(pick)
    count = _LINES + _LINES * _RUNS * _ROW
    return {"transit-board": (initial, count, _compute, list(_pages(initial, pick)))}


class _Board:
    """Materialize one row per trip and refresh affected rows once per batch."""
    __slots__ = ("_slots", "_answers")

    def __init__(self, initial, count):
        self._slots = list(initial)
        self._answers = [None] * count
        for line in range(_LINES):
            if initial[2 * line]:
                self._answers[line] = initial[2 * line + 1]
        for trip in range(_LINES * _RUNS):
            self._refresh(trip)

    def _refresh(self, trip):
        x, out = self._slots, self._answers
        idx = _INPUT + trip * _ROW
        q = _LINES + trip * _ROW
        at = x[idx]
        if at is None:
            out[q:q + _ROW] = [None] * _ROW
            return
        out[q] = at
        via = out[trip // _RUNS]
        for stop in range(1, _STOPS + 1):
            if via is not None and stop == 6:
                out[q + stop] = out[q + _STOPS + stop] = None
                continue  # Preserve the departure from 5.
            at += via if via is not None and stop == 7 else x[idx + _STOPS + stop]
            booked = x[idx + stop]
            if at < booked:
                at = booked
            out[q + stop] = at
            out[q + _STOPS + stop] = at - booked

    def apply(self, edits, requests):
        slots, out = self._slots, self._answers
        lines, trips = set(), set()
        for slot, value in edits.items():
            if slots[slot] == value:
                continue
            slots[slot] = value
            if slot < _INPUT:
                lines.add(slot // 2)
            else:
                trips.add((slot - _INPUT) // _ROW)
        for line in lines:
            via = slots[2 * line + 1] if slots[2 * line] else None
            if via != out[line]:
                out[line] = via
                trips.update(range(line * _RUNS, (line + 1) * _RUNS))
        for trip in trips:
            self._refresh(trip)
        if len(requests) < 2:
            return (out[requests[0]],) if requests else ()
        return itemgetter(*requests)(out)


def special(initial, count, compute):
    return _Board(initial, count)
