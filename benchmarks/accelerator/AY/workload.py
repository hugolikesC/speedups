"""Rank ride cards by planned arrival time via a shared approach and rest stop."""

from random import Random


# Names belong to the report schema. All changing values come from the payload.
_DETOUR = tuple(f"detour_{i}" for i in range(12))
_RIDE = tuple(f"ride_{i}" for i in range(24))
_STOP = tuple(f"stop_{i}" for i in range(24))
_CLOSED = tuple(f"closed_{i}" for i in range(12))
_LINK = tuple(f"link_{i}" for i in range(12))
_WAIT = tuple(f"wait_{i}" for i in range(16))


def label():
    return "Cycling routes with rest stops"


def k():
    return 6


def _approach(hub, read):
    path = 2 * hub + read(_DETOUR[hub])
    seconds = read(_RIDE[path]) + 600
    stop = read(_STOP[path])
    if read(_CLOSED[stop]):
        seconds += read(_LINK[stop])
        stop = 12 + stop // 3
    return seconds + read(_WAIT[stop])


def score(item, read):
    hub, minutes = divmod(item, 16)
    return _approach(hub, read) + 60 * minutes


def post(value):
    return -5 * ((value + 299) // 300)


def _winners(grades, first):
    # Earlier time buckets win. Byte search visits positions in ascending order.
    result = []
    limit = k()
    for grade in range(first, 40):
        pos = grades.find(grade)
        while pos >= 0:
            result.append(pos)
            if len(result) == limit:
                return tuple(result)
            pos = grades.find(grade, pos + 1)


def special(payload):
    initial, frames = payload
    fields = dict(initial)
    read = fields.__getitem__
    # Up to 180 approach minutes and a final leg of 0 through 15 minutes.
    curve = bytes((minutes + 4) // 5 for minutes in range(196))
    table = bytearray(256)
    previous = None
    minutes = [-1] * 12
    winning_hubs = set()
    cutoff = -1
    answers = []
    for changes, items in frames:
        refresh = items != previous
        if refresh:
            packed = bytes(items)
            previous = items
        if changes or not answers:
            fields.update(changes)
            # The small hub domain makes a full pass over routes practical.
            # Always follow the currently selected path and current stop.
            for hub in range(12):
                base = (_approach(hub, read) + 59) // 60
                if minutes[hub] == base:
                    continue
                minutes[hub] = base
                offset = 16 * hub
                table[offset:offset + 16] = curve[base:base + 16]
                # A changed nonwinner can enter even by tying the cutoff.
                if hub in winning_hubs or curve[base] <= cutoff:
                    refresh = True
        if refresh:
            grades = packed.translate(table)
            winners = _winners(grades, curve[min(minutes)])
            cutoff = grades[winners[-1]]
            winning_hubs = {items[pos] // 16 for pos in winners}
        answers.append(winners)
    return tuple(answers)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(n * random())

    def cards(district):
        result = []
        for _ in range(128 + draw(65)):
            # Most destinations are in the selected district. The remaining
            # cards are nearby alternatives on the wider map.
            hub = district + draw(3) if draw(3) else draw(12)
            result.append(16 * hub + draw(16))
        return tuple(result)

    def build(adverse):
        live = {}
        for h in range(12):
            direct = 1080 + draw(1441)
            live[_DETOUR[h]] = int(draw(5) == 0)
            live[_RIDE[2 * h]] = direct
            live[_RIDE[2 * h + 1]] = direct + 180 + draw(721)
            live[_STOP[2 * h]] = h
            live[_STOP[2 * h + 1]] = 3 * (h // 3) + (h + 1) % 3
            live[_CLOSED[h]] = int(draw(6) == 0)
            live[_LINK[h]] = 120 + draw(361)
        for key in _WAIT:
            live[key] = draw(901)
        initial = tuple(live.items())
        baseline = tuple(live[key] for key in _RIDE)

        frames = []
        for frame in range(32):
            phase = frame % 8
            if adverse or phase == 0:
                district = 3 * draw(4)
                items = cards(district)
            edits = {}
            if adverse and frame:
                # Independent event-day plans alter routes, rest stops and
                # estimates together while the map selection also changes.
                for h in range(12):
                    edits[_DETOUR[h]] = int(draw(3) == 0)
                    edits[_CLOSED[h]] = int(draw(4) == 0)
                for path, key in enumerate(_RIDE):
                    edits[key] = baseline[path] + draw(721) - 360
                    edits[_STOP[path]] = 3 * (path // 6) + draw(3)
                for key in _WAIT:
                    edits[key] = draw(1201)
            elif not adverse:
                if phase in (1, 4):
                    for stop in range(district, district + 3):
                        edits[_WAIT[stop]] = draw(901)
                    edits[_WAIT[12 + district // 3]] = draw(601)
                elif phase == 2:
                    for detour in (0, 1):
                        path = 2 * (district + draw(3)) + detour
                        edits[_RIDE[path]] = baseline[path] + draw(481) - 240
                elif phase == 3:
                    key = _CLOSED[district + draw(3)]
                    edits[key] = 1 - live[key]
                elif phase == 5:
                    key = _DETOUR[district + draw(3)]
                    edits[key] = 1 - live[key]
                elif phase == 6:
                    hub = district + draw(3)
                    key = _STOP[2 * hub + live[_DETOUR[hub]]]
                    edits[key] = district + (live[key] + 1) % 3
                # Phase seven is a redraw without new information.
            changes = tuple((key, value) for key, value in edits.items() if live[key] != value)
            live.update(changes)
            frames.append((changes, items))
        return initial, tuple(frames)

    return {"ordinary": build(False), "adverse": build(True)}
