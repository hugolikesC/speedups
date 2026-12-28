"""Choose freestanding sign locations for a public garden exhibit trail."""

from functools import cache
from operator import itemgetter
from random import Random


_WIDTH = 24
_COLLECTIONS = (
    "Rose", "Fern", "Iris", "Orchid", "Poppy", "Lily", "Tulip", "Lavender",
    "Peony", "Dahlia", "Bamboo", "Cactus",
)
_DISPLAYS = (
    "Walk", "Court", "Gallery", "Collection", "Border", "Terrace", "Display",
    "Pavilion", "Garden", "Alcove", "Showcase", "Path",
)
_INVITATIONS = (
    "Join the guided walk", "Collect a trail map", "Find the next exhibit",
    "Pick up a sketch sheet", "Look for the print workshop", "Start the audio tour",
    "Collect a souvenir stamp", "See the display of historic garden plans",
)
_PLACES = (
    "east gate", "garden library", "visitor pavilion", "clock tower", "west arch",
    "north terrace", "courtyard fountain", "main entrance", "exhibition hall",
    "pottery studio", "lower lawn", "stone bridge",
)
_DETAILS = (
    "Follow the blue arrows.", "Look for the red banner above the path.",
    "Allow twenty minutes for the full circuit.", "Ask at the desk for large print.",
    "The shaded path is marked on the trail map.", "The last tour starts at four.",
    "A shorter route returns through the courtyard.", "The next stop has seating.",
)


def label():
    return "Garden exhibit sign printing and stand allocation"


def _notice(rng):
    first = f"{rng.choice(_INVITATIONS)} at the {rng.choice(_PLACES)}."
    if rng.randrange(5):
        return first + " " + rng.choice(_DETAILS)
    return first


def _trail(rng, turnover):
    titles = [f"{name} {place}" for name in _COLLECTIONS for place in _DISPLAYS]
    rng.shuffle(titles)
    size = len(titles)
    rails = tuple(rng.randint(4, 7) for _ in titles)
    notices = () if turnover else tuple(_notice(rng) for _ in range(16))
    frames = []
    for day in range(12 if turnover else 24):
        if day == 0:
            stations = range(size)
        elif turnover:
            stations = rng.sample(range(size), rng.randint(size // 2, size))
        else:
            stations = rng.sample(range(size), rng.randint(16, 24))
        frames.append(tuple(
            (i, rails[i], titles[i], _notice(rng) if turnover else rng.choice(notices))
            for i in stations
        ))
    return 6, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _trail(rng, False), "turnover": _trail(rng, True)}


def _wrap(text):
    """Break at the last space that lets the leading words fit."""
    lines = []
    start = 0
    while len(text) - start > _WIDTH:
        end = text.rindex(" ", start, start + _WIDTH + 1)
        lines.append(text[start:end])
        start = end + 1
    lines.append(text[start:])
    return tuple(lines)


def _body(record):
    return _wrap(record[3])


def direct(payload):
    stands, frames = payload
    cards = [None] * len(frames[0])
    wrap = cache(_wrap)
    pressure = itemgetter(1)
    replies = []
    for edits in frames:
        for station, rows, title, text in edits:
            lines = wrap(text)
            cards[station] = (station, 1 + len(lines) - rows, title, lines)
        # Cards stay in station order, so stable sorting breaks pressure ties.
        replies.append(tuple(sorted(cards, key=pressure, reverse=True)[:stands]))
    return tuple(replies)


def integrated(engine, payload):
    stands, frames = payload
    cards = [None] * len(frames[0])
    layout = engine.map(_body, key=itemgetter(3))
    ranking = None
    replies = []
    for edits in frames:
        replacements = []
        for (station, rows, title, _), lines in zip(edits, layout.apply(edits)):
            pressure = 1 + len(lines) - rows
            prior = cards[station]
            if prior is not None and prior[1] != pressure:
                replacements.append((station, pressure))
            # A title or copy edit can change the print job at equal pressure.
            cards[station] = (station, pressure, title, lines)
        if ranking is None:
            ranking = engine.rank(tuple(card[1] for card in cards), stands)
        leaders = ranking.apply(tuple(replacements))
        replies.append(tuple(map(cards.__getitem__, leaders)))
    return tuple(replies)
