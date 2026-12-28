"""Prepare model railway running cards and mark platform references for print."""

import re
from random import Random


_PLATFORM = r"\bPlatform (?P<number>[1-9][0-9]?)(?P<bay>[AB])?\b"


def label():
    return "Model railway running cards with platform highlights"


def _resolve(code, read):
    line, direction, start, note = read(f"run_{code}")
    route = read(f"via_{line}")
    stations, legs = read(f"path_{line}_{route}")
    if direction:
        stations = stations[::-1]
        legs = legs[::-1]
    calls = tuple((read(f"label_{station}"), read(f"platform_{station}_{direction}"))
                  for station in stations)
    return code, start, read(f"dwell_{line}"), legs, calls, note


def _timetable(plan):
    code, seconds, dwell, legs, calls, note = plan
    timed = []
    for i, (station, platform) in enumerate(calls):
        if i:
            seconds += legs[i - 1]
            if i < len(calls) - 1:
                seconds += dwell
        # The card shows departures until the final arrival. Keep seconds
        # for accumulation and round only the displayed time.
        timed.append(((seconds + 30) // 60 % 1440, station, platform))
    return code, tuple(timed), note


def _card(timetable):
    code, calls, note = timetable
    lines = [f"{code} to {calls[-1][1]}"]
    for minute, station, platform in calls:
        lines.append(f"{minute // 60:02d}:{minute % 60:02d} {station} Platform {platform}")
    if note:
        lines.append(note)
    return "\n".join(lines)


def direct(payload):
    setup, frames = payload
    fields = dict(setup)
    read = fields.__getitem__
    find = re.compile(_PLATFORM).finditer
    replies = []
    for changes, codes in frames:
        fields.update(changes)
        cards = []
        for code in codes:
            text = _card(_timetable(_resolve(code, read)))
            highlights = tuple((m.span(), m[1], m[2]) for m in find(text))
            cards.append((text, highlights))
        replies.append(tuple(cards))
    return tuple(replies)


def integrated(engine, payload):
    setup, frames = payload
    cards = engine.watch(_resolve, dict(setup)).then(_timetable).then(_card)
    search = engine.search(_PLATFORM)
    replies = []
    for changes, codes in frames:
        texts = cards.apply(codes, dict(changes))
        matches = search.apply(texts)
        replies.append(tuple(
            (text, tuple((hit.spans[0], hit.values[1], hit.values[2]) for hit in hits))
            for text, hits in zip(texts, matches)
        ))
    return tuple(replies)


def inputs(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def choose(seq):
        return seq[pick(len(seq))]

    labels = (("Cinder Quay", "Cinder Qy"), ("Pine Cutting", "Pine Ct"),
              ("Lime Kiln", "Kiln"), ("Copper Bridge", "Copper Br"),
              ("Lantern Hill", "Lantern"), ("Canal Wharf", "Wharf"),
              ("Tinworks", "Tin Works"), ("Moss Junction", "Moss Jct"),
              ("Café Sidings", "Café"), ("Windmill Halt", "Windmill"))
    layout = (("Q", (0, 1, 2, 3), (0, 1, 4, 5, 3)),
              ("M", (6, 2, 3, 7), (6, 4, 5, 3, 7)),
              ("F", (0, 1, 4, 8), (0, 9, 5, 8)))
    notes = (None, None, "Parcels from Platform 1B.", "Meet the local at Platform 2.",
             "Collect the token at the junction.", "Change from Platform 1 to Platform 2A.")
    codes = tuple(f"{line}{trip}" for trip in range(1, 9) for line, _, _ in layout)

    def service(code, opening, spacing):
        trip = int(code[1:]) - 1
        offset = "QMF".index(code[0]) * 4
        departure = opening + 60 * (trip * spacing + offset) + pick(4) * 15
        return code[0], trip % 2, departure, choose(notes)

    def session(turnover):
        fields = {}
        for station, names in enumerate(labels):
            fields[f"label_{station}"] = names[0]
            for direction in (0, 1):
                fields[f"platform_{station}_{direction}"] = str(direction + 1) + choose(("", "A", "B"))
        for line, main, loop in layout:
            fields[f"via_{line}"] = pick(2)
            fields[f"dwell_{line}"] = 30 + 15 * pick(4)
            for variant, path in enumerate((main, loop)):
                legs = tuple(90 + 15 * pick(9) for _ in path[1:])
                fields[f"path_{line}_{variant}"] = path, legs

        opening = (8 + pick(3)) * 3600
        for code in codes:
            fields[f"run_{code}"] = service(code, opening, 30)
        setup = tuple(fields.items())
        frames = []
        for t in range(24):
            changes = {}
            if t and turnover:
                # Try another day plan with a new starting slot, headway
                # and operating instructions across the whole layout.
                opening = (7 * 60 + 5 * pick(60)) * 60
                spacing = choose((24, 26, 28, 30, 32))
                for code in codes:
                    changes[f"run_{code}"] = service(code, opening, spacing)
                for line, _, _ in layout:
                    changes[f"via_{line}"] = pick(2)
                    changes[f"dwell_{line}"] = 30 + 15 * pick(5)
                for station in range(len(labels)):
                    direction = pick(2)
                    changes[f"platform_{station}_{direction}"] = str(direction + 1) + choose(("", "A", "B"))
            elif t:
                line = choose(layout)[0]
                station = pick(len(labels))
                if t % 8 == 1:
                    key = f"platform_{station}_{pick(2)}"
                    changes[key] = choose(("1", "1A", "2", "2B", "3"))
                elif t % 8 == 2:
                    key = f"run_{choose(codes)}"
                    route, direction, start, note = fields[key]
                    changes[key] = route, direction, start + 15, note
                elif t % 8 == 3:
                    changes[f"via_{line}"] = 1 - fields[f"via_{line}"]
                elif t % 8 == 4:
                    # Revise travel time on the currently unused path.
                    other = 1 - fields[f"via_{line}"]
                    key = f"path_{line}_{other}"
                    path, legs = fields[key]
                    changes[key] = path, (legs[0] + 15,) + legs[1:]
                elif t % 8 == 5:
                    key = f"label_{station}"
                    long, short = labels[station]
                    changes[key] = short if fields[key] == long else long
                elif t % 8 == 6:
                    key = f"run_{choose(codes)}"
                    changes[key] = fields[key][:3] + (choose(notes),)
                elif t % 8 == 7:
                    changes[f"dwell_{line}"] = 30 + 15 * pick(5)
            fields.update(changes)
            frames.append((tuple(changes.items()), codes))
        return setup, tuple(frames)

    return {"local": session(False), "turnover": session(True)}
