"""Plan exhibit signs from complete drafts of a public garden walking guide."""

from collections import Counter
from random import Random
import re


_CODES = (
    "Fern_Court", "PalmDeck", "RoseArch", "DuneWalk", "OrchidWing", "Glasshouse2",
    "MossWall", "BambooCourt", "AlpineHall", "WinterCourt", "LilyPool", "GrassRing",
    "CedarPath", "ShadeArch", "MapleRise", "PineRoom", "Meadow", "CactusBay",
    "OrchardEnd", "WillowBank", "HerbCircle", "FigLane", "OakPlaza", "VineTrellis",
)
_DIRECTIONS = ("take the left path", "follow the ramp", "via the courtyard",
               "cross the bridge", "use the side gate", "past the fountain")


def label():
    return "Garden guide exhibit sign printing and rail allocation"


def _walk(pick):
    choices = list(_CODES)
    return [(choices.pop(pick(len(choices))), _DIRECTIONS[pick(len(_DIRECTIONS))])
            for _ in range(10)]


def _guide(walks):
    lines = []
    for number, walk in enumerate(walks, 1):
        lines.append(f"Garden walk {number:02d}")
        for stop, (code, direction) in enumerate(walk, 1):
            lines.append(f"  {stop:02d} | {code} | {direction}")
    return ("\n".join(lines) + "\n").encode("ascii")


def _session(pick, turnover):
    catalogue = []
    for code in _CODES:
        count = 2 + pick(3)
        catalogue.append((code, count, 20 + pick(115), pick(count + 1), pick(count + 1)))
    frames = []
    for step in range(24):
        edits = []
        if step == 0 or turnover:
            walks = [_walk(pick) for _ in range(10)]
        if step and turnover:
            # Another programme brings different rail bookings and print stock.
            for code, count, _, _, _ in catalogue:
                edits.append((code + "_cm", 20 + pick(115)))
                edits.append((code + "_wide", pick(count + 1)))
                edits.append((code + "_small", pick(count + 1)))
        elif step:
            revise = pick(5) != 0
            if revise:
                walk = walks[pick(len(walks))]
                other = [code for code in _CODES if all(code != c for c, _ in walk)]
                walk[pick(len(walk))] = (other[pick(len(other))],
                                         _DIRECTIONS[pick(len(_DIRECTIONS))])
            if not revise or pick(3):
                code, count, _, _, _ = catalogue[pick(len(catalogue))]
                field = ("_cm", "_wide", "_small")[pick(3)]
                value = 20 + pick(115) if field == "_cm" else pick(count + 1)
                edits.append((code + field, value))
        frames.append((_guide(walks), tuple(edits)))
    return (8, tuple(catalogue)), tuple(frames)


def inputs(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {"local": _session(pick, False), "turnover": _session(pick, True)}


def _setup(catalogue):
    vocabulary, requests, fields = [], [], {}
    for code, count, space, wide, small in catalogue:
        vocabulary.append(code.encode("ascii"))
        requests.append((code, count))
        fields[code + "_cm"] = space
        fields[code + "_wide"] = wide
        fields[code + "_small"] = small
    return tuple(vocabulary), tuple(requests), fields


def _fit(request, read):
    code, count = request
    available = read(code + "_cm")
    if available >= 28 * count:
        return 28, count, read(code + "_wide")
    if available >= 14 * count:
        return 14, count, read(code + "_small")
    return None


def _print_plan(fit):
    if fit is None:
        return "guide", 0, 0, 0
    width, count, ready = fit
    missing = count - ready
    per_sheet = 56 // width
    sheets = (missing + per_sheet - 1) // per_sheet
    return ("wide" if width == 28 else "small"), width * count, missing, sheets


def direct(payload):
    (k, catalogue), frames = payload
    vocabulary, requests, fields = _setup(catalogue)
    find = re.compile(rb"\b[A-Za-z_]\w*\b").findall
    ids = range(len(vocabulary))
    read = fields.__getitem__
    replies = []
    for guide, edits in frames:
        fields.update(edits)
        counts = Counter(find(guide))
        leaders = sorted(ids, key=lambda i: counts[vocabulary[i]], reverse=True)[:k]
        replies.append(tuple((requests[i][0], _print_plan(_fit(requests[i], read)))
                             for i in leaders))
    return tuple(replies)


def integrated(engine, payload):
    (k, catalogue), frames = payload
    vocabulary, requests, fields = _setup(catalogue)
    featured = engine.words(vocabulary, k)
    orders = engine.watch(_fit, fields).then(_print_plan)
    replies = []
    for guide, edits in frames:
        batch = tuple(requests[i] for i in featured.apply(guide))
        plans = orders.apply(batch, dict(edits))
        replies.append(tuple((req[0], plan) for req, plan in zip(batch, plans)))
    return tuple(replies)
