"""Print-ready notices and map links for a library service desk."""

import re
from random import Random
from textwrap import TextWrapper


_LOCATION = r"\bL([1-9])-([SDR][0-9]{2})\b"
_EVENTS = ("Bookbinding", "Local history workshop", "Map reading", "Open studio",
           "Poetry exchange", "Printmaking", "Illustration group", "Paper folding")


def label():
    return "Library shelf labels hold slips and room directions"


def _resolve(slot, read):
    kind, detail, site = read(slot)
    if kind == "hold" and detail != "ready":
        return kind, detail, None, None
    home, diversion = read(site)
    return kind, detail, home, read(diversion) if diversion is not None else None


def _address(point):
    level, area, number = point
    return f"L{level}-{area}{number:02d}"


def _time(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _sentence(record):
    kind, detail, home, diversion = record
    if kind == "shelf":
        low, high = detail
        subject = f"Books {low:03d}–{high:03d}"
    elif kind == "hold":
        if detail == "queued":
            return "Hold queued."
        if detail == "transit":
            return "Hold in transit."
        subject = "Hold pickup"
    else:
        title, start, duration = detail
        subject = f"{title} {_time(start)}–{_time(start + duration)}"
    if diversion is None:
        return f"{subject} at {_address(home)}."
    return f"{subject} moved from {_address(home)} to {_address(diversion)}."


def _layout():
    return TextWrapper(width=32, subsequent_indent="  ", break_long_words=False,
                       break_on_hyphens=False).fill


def direct(payload):
    initial, frames = payload
    fields = dict(initial)
    read = fields.__getitem__
    wrap = _layout()
    find = re.compile(_LOCATION).finditer
    output = []
    for changes, slots in frames:
        fields.update(changes)
        cards = []
        for slot in slots:
            text = wrap(_sentence(_resolve(slot, read)))
            links = tuple((m.start(), m.end(), int(m[1]), m[2]) for m in find(text))
            cards.append((text, links))
        output.append(tuple(cards))
    return tuple(output)


def integrated(engine, payload):
    initial, frames = payload
    notices = engine.watch(_resolve, dict(initial)).then(_sentence).then(_layout())
    links = engine.search(_LOCATION)
    output = []
    for changes, slots in frames:
        texts = notices.apply(slots, dict(changes))
        matches = links.apply(texts)
        cards = []
        for text, row in zip(texts, matches):
            targets = tuple((*hit.spans[0], int(hit.values[1]), hit.values[2]) for hit in row)
            cards.append((text, targets))
        output.append(tuple(cards))
    return tuple(output)


def _jobs(rng):
    tasks = {}
    for i, section in enumerate(rng.sample(range(100), 24)):
        tasks[f"s{i}"] = ("shelf", (10 * section, 10 * section + 9), f"S{section // 5}")
    for i in range(24):
        status = rng.choice(("queued", "transit", "ready"))
        tasks[f"h{i}"] = ("hold", status, f"D{rng.randrange(4)}")
    # One booking per selected room-hour, with no overlap.
    for i, slot in enumerate(rng.sample(range(12 * 8), 24)):
        hour, room = divmod(slot, 12)
        details = rng.choice(_EVENTS), 60 * (9 + hour), rng.choice((30, 45, 60))
        tasks[f"b{i}"] = ("booking", details, f"R{room}")
    return tasks


def _stream(rng, turnover):
    fields = {}
    for area, count in (("S", 20), ("D", 4), ("R", 12)):
        fields[area + "X"] = (rng.randrange(1, 5), area, 90)
        for i in range(count):
            fields[f"{area}{i}"] = ((1 + i % 4, area, 1 + i // 4), None)
    jobs = _jobs(rng)
    fields.update(jobs)
    initial = tuple(fields.items())
    queue = list(jobs)
    # Eight shelf ranges also need a label at the opposite aisle end.
    queue.extend(rng.sample([f"s{i}" for i in range(24)], 8))
    frames = []
    diverted = {}
    for page in range(18):
        changes = {}
        if page and turnover:
            changes.update(_jobs(rng))
            rng.shuffle(queue)
        elif page:
            slot = f"h{rng.randrange(24)}"
            _, status, site = fields[slot]
            stage = {"queued": "transit", "transit": "ready", "ready": "queued"}[status]
            changes[slot] = ("hold", stage, site)
            if page % 3 == 0:
                slot = f"b{rng.randrange(24)}"
                _, (title, start, duration), site = fields[slot]
                changes[slot] = ("booking", (title, start, 90 - duration), site)
        # Each area has one alternate location. Reopen the previous site
        # before directing another site there.
        if turnover or page % 4 == 0:
            area = rng.choice(("S", "D", "R"))
            if area in diverted:
                old = diverted[area]
                changes[old] = (fields[old][0], None)
            task = {"S": "s", "D": "h", "R": "b"}[area] + str(rng.randrange(24))
            site = changes.get(task, fields[task])[2]
            changes[site] = (fields[site][0], area + "X")
            diverted[area] = site
        fields.update(changes)
        frames.append((tuple(changes.items()), tuple(queue)))
    return initial, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
