"""Compare traffic readings and incident reports on two corridors at a time."""

from operator import itemgetter
from random import Random


_ROADS, _PAIRS = 16, 6
_INPUTS, _QUESTIONS = 50, 40  # per corridor
_UP, _DOWN, _GAP, _PERCENT, _RANK, _TEXT = 0, 6, 12, 18, 24, 30
_LIVE, _ALERTS, _LEAD, _HEADLINE = 36, 37, 38, 39


def _compute(q, read, ask):
    road, kind = divmod(q, _QUESTIONS)
    base = road * _INPUTS
    start = q - kind
    if kind < _LIVE:
        row = kind % _PAIRS
        p = base + 2 + 8 * row
        k = start + row
        if kind < _GAP:
            sensor = p if kind < _DOWN else p + 2
            return read(sensor) if read(sensor + 1) >= read(base) else None
        if kind < _PERCENT:
            down = ask(k + _DOWN)
            if down is None:
                return None
            up = ask(k + _UP)
            return None if up is None else up - down
        if kind < _RANK:
            down = ask(k + _DOWN)
            return None if down is None else 100 * down // read(p + 4)
        if kind < _TEXT:
            event = read(p + 5)
            if event is not None:
                return 5 if event == "Closed" else 4
            percent = ask(k + _PERCENT)
            if percent is None:
                return 1
            if percent < 50:
                gap = ask(k + _GAP)
                if gap is not None and gap >= read(base + 1):
                    return 3
            return 2 if percent < 75 else 0

        rank = ask(k + _RANK)
        if rank == 0:
            return None
        name = read(p + 7)
        if rank >= 4:
            return f"{name} — {read(p + 5)}. {read(p + 6)}"
        if rank == 1:
            return f"{name} — downstream data unavailable."
        down = ask(k + _DOWN)
        if rank == 3:
            return f"{name} — queue at {down} km/h, {ask(k + _GAP)} km/h below upstream."
        return f"{name} — {down} km/h, {ask(k + _PERCENT)}% of normal."

    if kind == _LIVE:
        return sum(1 for i in range(_PAIRS) if ask(start + _DOWN + i) is not None)
    if kind == _ALERTS:
        return sum(1 for i in range(_PAIRS) if ask(start + _RANK + i) >= 3)
    if kind == _LEAD:
        best, leader = 0, None
        for i in range(_PAIRS):
            rank = ask(start + _RANK + i)
            if rank > best:
                best, leader = rank, i
                if best == 5:
                    break
        return leader
    leader = ask(start + _LEAD)
    return None if leader is None else ask(start + _TEXT + leader)


class _Reports:
    """Invalidate by corridor, calculate requested dirty corridors in one pass."""

    def __init__(self, initial, count):
        self.raw = list(initial)
        self.answers = [None] * count
        self.owner = tuple(q // _QUESTIONS for q in range(count))
        self.dirty = set(range(count // _QUESTIONS))

    def _refresh(self, road):
        raw, answers = self.raw, self.answers
        base = road * _INPUTS
        start = road * _QUESTIONS
        minimum, threshold = raw[base:base + 2]
        live = alerts = best = 0
        leader = headline = None
        for i in range(_PAIRS):
            p = base + 2 + 8 * i
            up, n_up, down, n_down, normal, event, note, name = raw[p:p + 8]
            if n_up < minimum:
                up = None
            if n_down < minimum:
                down = None
            gap = percent = None
            if down is not None:
                live += 1
                percent = down * 100 // normal
                if up is not None:
                    gap = up - down
            if event is not None:
                rank = 5 if event == "Closed" else 4
                text = f"{name} — {event}. {note}"
            elif down is None:
                rank = 1
                text = f"{name} — downstream data unavailable."
            elif percent < 50 and gap is not None and gap >= threshold:
                rank = 3
                text = f"{name} — queue at {down} km/h, {gap} km/h below upstream."
            elif percent < 75:
                rank = 2
                text = f"{name} — {down} km/h, {percent}% of normal."
            else:
                rank, text = 0, None
            if rank >= 3:
                alerts += 1
            if rank > best:
                best, leader, headline = rank, i, text
            k = start + i
            answers[k] = up
            answers[k + _DOWN] = down
            answers[k + _GAP] = gap
            answers[k + _PERCENT] = percent
            answers[k + _RANK] = rank
            answers[k + _TEXT] = text
        answers[start + _LIVE:start + _HEADLINE + 1] = live, alerts, leader, headline

    def apply(self, edits, requests):
        raw, dirty = self.raw, self.dirty
        for i, value in edits.items():
            raw[i] = value
            dirty.add(i // _INPUTS)
        if not requests:
            return ()
        if len(requests) == 1:
            q = requests[0]
            road = self.owner[q]
            if road in dirty:
                self._refresh(road)
                dirty.remove(road)
            return (self.answers[q],)
        # The same gather selects owner IDs and then the ordered answers.
        take = itemgetter(*requests)
        if dirty:
            for road in dirty.intersection(take(self.owner)):
                self._refresh(road)
                dirty.remove(road)
        return take(self.answers)


def special(initial, count, compute):
    return _Reports(initial, count)


def cases(seed: int):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    roads = ("Canal", "Station", "Bay", "Hill", "Harbour", "Orchard", "Vista", "Lake",
             "Ridge", "Valley", "Meadow", "Quarry", "Grove", "Civic", "Museum", "Park")
    crossings = ("Oak", "Ash", "Elm", "Pine", "Maple", "Birch")
    events = (
        ("Roadworks", "One lane occupied.", "Crew packing up."),
        ("Stalled bus", "Left lane blocked.", "Recovery vehicle on site."),
        ("Closed", "Parade in progress.", "Barriers being removed."),
    )

    def readings(normal, phase):
        # A slow wave of congestion with independent sample quality.
        loss = 9 * max(0, 5 - abs(phase % 12 - 6))
        up = max(0, normal - loss // 4 + pick(11) - 5)
        down = max(0, normal - loss + pick(9) - 4)
        return (up if pick(30) else None, pick(36),
                down if pick(30) else None, pick(36))

    initial = []
    updates = [{} for _ in range(128)]
    for d, road in enumerate(roads):
        initial.extend((4 + pick(4), 12 + pick(9)))
        for i, cross in enumerate(crossings):
            normal = 40 + 5 * pick(7)
            name = f"{road} Road at {cross} Street"
            initial.extend((*readings(normal, 3 * d + 5 * i), normal, None, "", name))
        # Prepare a draft before publication and revise it while the event is live.
        p = d * _INPUTS + 2 + 8 * pick(_PAIRS)
        event, note, revision = events[pick(len(events))]
        publish = 4 + 5 * d + pick(3)
        updates[publish - 2][p + 6] = note
        updates[publish][p + 5] = event
        updates[publish + 12][p + 6] = revision
        updates[publish + 32][p + 5] = None

    offset = pick(_ROADS)
    for tick in range(1, len(updates)):
        # Two independent feeds refresh between consecutive page requests.
        for j in (0, 1):
            d = (offset + 2 * tick + j) % _ROADS
            for i in range(_PAIRS):
                p = d * _INPUTS + 2 + 8 * i
                phase = 3 * d + 5 * i + 1 + (tick - 1) // 8
                updates[tick].update(enumerate(readings(initial[p + 4], phase), p))
        if tick % 15 == 0:
            updates[tick][_INPUTS * pick(_ROADS)] = 4 + pick(4)

    frames = []
    for tick, edits in enumerate(updates):
        if tick % 8 == 0:
            order = list(range(_ROADS))
            for j in range(_ROADS - 1, 0, -1):
                i = pick(j + 1)
                order[i], order[j] = order[j], order[i]
        # A condensed incident view, all columns or the usual comparison.
        mode = pick(6)
        if mode == 0:
            columns = (_RANK, _TEXT)
        elif mode == 1:
            columns = (_UP, _DOWN, _GAP, _PERCENT, _RANK, _TEXT)
        else:
            columns = (_DOWN, _GAP, _PERCENT, _TEXT)
        page = []
        first = 2 * (tick % 8)
        for d in order[first:first + 2]:
            start = d * _QUESTIONS
            page.extend((start + _HEADLINE, start + _ALERTS, start + _LIVE))
            for i in range(_PAIRS):
                k = start + i
                page.extend(k + col for col in columns)
            focus = start + pick(_PAIRS)
            page.extend((focus, focus + _RANK, focus + _TEXT))
        frames.append((edits, () if tick % 29 == 9 else tuple(page)))
    return {"corridor-comparison": (tuple(initial), _ROADS * _QUESTIONS, _compute, frames)}
