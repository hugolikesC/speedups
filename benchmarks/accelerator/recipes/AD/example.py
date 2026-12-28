"""Revise theatre rehearsal times from scene cards in running order."""

import re
from operator import add
from random import Random


_RUN = (rb"(?m)^RUN +earliest=([0-9]{1,4}) +takes=([1-9][0-9]?)"
        rb" +minutes=([1-9][0-9]?) +deck=([0-9]{1,2}) +light=([0-9]{1,2})\r?$")
_SCENES = (
    b"Overture", b"Harbour", b"First ferry", b"Market", b"Post office",
    b"The letter", b"Quayside", b"Departure", b"Open sea", b"Fog",
    b"Return crossing", b"Breakwater", b"The bell", b"Pier", b"Dawn", b"Finale",
)
_NOTES = (
    b"Keep the centre lane clear for the next entrance.",
    b"Mark the exits before the first pass.",
    b"Check the back row sightline on the last pass.",
    b"Set the small props on the left table.",
    b"Pick up from the last line of the previous scene.",
    b"Rehearse the transition before adding playback.",
)
_CUES = (
    b"House fade on the downbeat", b"Sound out on the exit",
    b"Hold the last look", b"Bring up the backlight on the entrance",
)


def label():
    return "Theatre rehearsal calls and scene changes"


def _draft(rng):
    gap = rng.choice((15, 20, 20, 25))
    return [[10 + gap * i + 15 * (i // 8), rng.choice((1, 2, 2, 3)),
             rng.randint(4, 8), rng.randint(1, 7), rng.randint(1, 6),
             rng.choice(_NOTES), rng.choice(_CUES)] for i in range(len(_SCENES))]


def _revise(rng, draft):
    row = rng.choice(draft)
    field = rng.randrange(7)
    if field == 0:
        row[0] = max(0, row[0] + rng.choice((-5, 5)))
    elif field < 5:
        row[field] = max(1, row[field] + rng.choice((-1, 1)))
    else:
        row[field] = rng.choice(_NOTES if field == 5 else _CUES)


def _cards(draft):
    return tuple(
        (b"SCENE %02d / %s\nNOTES %s\n"
         b"RUN earliest=%03d takes=%d minutes=%d deck=%d light=%d\n"
         b"CUE %s\n") % (i + 1, _SCENES[i], note, earliest, takes, minutes, deck, light, cue)
        for i, (earliest, takes, minutes, deck, light, note, cue) in enumerate(draft)
    )


def inputs(seed):
    rng = Random(seed)
    draft = _draft(rng)
    local = [_cards(draft)]
    for _ in range(31):
        _revise(rng, draft)
        local.append(_cards(draft))
    turnover = tuple(_cards(_draft(rng)) for _ in range(32))
    return {"local": tuple(local), "turnover": turnover}


def direct(payload):
    find = re.compile(_RUN).search
    replies = []
    for cards in payload:
        wrap = 0
        times = []
        for card in cards:
            earliest, takes, minutes, deck, light = map(int, find(card).groups())
            ready = wrap + max(deck, light)
            start = (max(earliest, ready) + 4) // 5 * 5
            wrap = start + takes * minutes + takes - 1
            times.extend((ready, start, wrap))
        replies.append(tuple(times))
    return tuple(replies)


def _call_time(earliest, ready):
    return (max(earliest, ready) + 4) // 5 * 5


def _duration(takes, minutes):
    return takes * minutes + (takes - 1)


def _schedule(engine, rows):
    graph = engine.graph()
    wrap = graph.input(0)
    controls = []
    targets = []
    for row in rows:
        fields = tuple(graph.input(int(value)) for value in row[1:])
        controls.append(fields)
        earliest, takes, minutes, deck, light = fields
        changeover = graph.call(max, deck, light)
        ready = graph.call(add, wrap, changeover)
        start = graph.call(_call_time, earliest, ready)
        duration = graph.call(_duration, takes, minutes)
        wrap = graph.call(add, start, duration)
        targets.extend((ready, start, wrap))
    return graph.compile(*targets), controls


def integrated(engine, payload):
    search = engine.search(_RUN)
    replies = []
    previous = None
    for cards in payload:
        rows = tuple(matches[0].values for matches in search.apply(cards))
        edits = {}
        if previous is None:
            schedule, controls = _schedule(engine, rows)
        elif rows != previous:
            for fields, before, after in zip(controls, previous, rows):
                if before != after:
                    # Capture zero is the entire RUN line.
                    for i, handle in enumerate(fields, 1):
                        if before[i] != after[i]:
                            edits[handle] = int(after[i])
        replies.append(schedule.apply(edits))
        previous = rows
    return tuple(replies)
