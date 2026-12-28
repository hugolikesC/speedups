"""A copy desk queue for the museum's electronic exhibit labels."""

from functools import lru_cache
from operator import itemgetter
from random import Random


_GALLERIES = ("Atrium", "North Hall", "Loft", "Studio", "West Court", "Annex")
_OBJECTS = ("Wall hanging", "Rug", "Curtain", "Table runner", "Throw", "Woven panel",
            "Bed cover", "Floor mat", "Tapestry", "Room divider")
_TECHNIQUES = (
    "Narrow bands of twill alternate with plain weave.",
    "Knotted wool forms a grid of raised squares.",
    "The maker used a second weft to draw the stripes.",
    "A linen warp supports loops of dyed yarn.",
    "Two shades of cotton form the diamond pattern.",
    "The border repeats a stepped motif in silk.",
)
_DETAILS = (
    "A change of thread is visible at the top edge.",
    "The reverse reveals the order of the colours.",
    "Look for a break in the pattern near the centre.",
    "The edges still show traces of the original dye.",
    "A later repair follows the lines of the weave.",
)


def label():
    return "Museum gallery labels with the most lines to trim"


def _captions(rng):
    brief = f"{rng.choice(_OBJECTS)}, {rng.randrange(1850, 1990)}. {rng.choice(_TECHNIQUES)}"
    return brief, brief + " " + rng.choice(_DETAILS)


def _stream(rng, turnover):
    # Two screens initially feature each exhibit in the digital catalogue.
    variants = []
    initial = []
    for gallery in _GALLERIES:
        for _ in range(20):
            exhibit = len(variants)
            variants.append(_captions(rng))
            panel = (rng.choice((18, 22, 26)), rng.choice((3, 4, 5)),
                     rng.choice(variants[exhibit]))
            for _ in range(2):
                initial.append((len(initial), gallery, exhibit, panel))

    current = initial.copy()
    next_exhibit = len(variants)
    frames = [()]  # Opening queue before the first editorial batch.
    for _ in range(15):
        if turnover:
            slots = rng.sample(range(len(current)), 64)
        else:
            start = 40 * rng.randrange(len(_GALLERIES))
            slots = rng.sample(range(start, start + 40), 18)
        batch = []
        for slot in slots:
            _, gallery, exhibit, (width, height, text) = current[slot]
            if turnover:
                exhibit = next_exhibit
                next_exhibit += 1
                text = rng.choice(_captions(rng))
            else:
                brief, expanded = variants[exhibit]
                text = brief if text == expanded else expanded
            row = (slot, gallery, exhibit, (width, height, text))
            current[slot] = row
            batch.append(row)
        frames.append(tuple(batch))
    return (12, tuple(initial)), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _overflow(panel):
    """Greedy word wrapping on a fixed character grid. Each word fits a row."""
    width, height, text = panel
    lines = used = 0
    for word in text.split():
        size = len(word)
        if not used or used + 1 + size > width:
            lines += 1
            used = size
        else:
            used += 1 + size
    return lines - height


def _queue(places, current, scores):
    return tuple((i, current[i][1], current[i][2], scores[i]) for i in places)


def direct(payload):
    (k, initial), frames = payload
    measure = lru_cache(maxsize=len(initial))(_overflow)
    current = list(initial)
    scores = [measure(row[3]) for row in initial]
    positions = range(len(scores))
    answers = []
    for edits in frames:
        for row in edits:
            slot = row[0]
            current[slot] = row
            scores[slot] = measure(row[3])
        places = sorted(positions, key=scores.__getitem__, reverse=True)[:k]
        answers.append(_queue(places, current, scores))
    return tuple(answers)


def integrated(engine, payload):
    (k, initial), frames = payload
    measure = engine.map(lambda row: _overflow(row[3]), key=itemgetter(3))
    opening = measure.apply(initial)
    ranking = engine.rank(opening, k)
    current = list(initial)
    scores = list(opening)
    answers = []
    for edits in frames:
        replacements = []
        for row, value in zip(edits, measure.apply(edits)):
            slot = row[0]
            current[slot] = row
            scores[slot] = value
            replacements.append((slot, value))
        places = ranking.apply(tuple(replacements))
        answers.append(_queue(places, current, scores))
    return tuple(answers)
