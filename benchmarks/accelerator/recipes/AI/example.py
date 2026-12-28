"""Choose three departure cards to proofread after a timetable revision."""

import re
from heapq import nlargest
from operator import itemgetter
from random import Random


_DEPARTURE = (r"(?m)^DEP (?:[01][0-9]|2[0-3]):[0-5][0-9]  "
              r"([A-Z]+(?: [A-Z]+)*)  P([1-4][AB]?)$")
_PROOFS = 3
_STATIONS = ("REED BAY", "MILL QUAY", "PINE HILL", "WEST ARCH", "MOSS VALE")
_TERMINI = ("ASH CUT", "WINDMILL SIDING", "SILVER LOCK", "WILLOW JUNCTION",
            "BRAMBLE MILL", "LOWER MARSH WHARF", "HIGH MEADOW", "ELM BRIDGE")
_PLATFORMS = ("1", "2", "3", "4", "1A", "1B", "2A", "2B")


def label():
    return "Model railway departure cards needing the smallest type"


def _departure(rng, slot):
    minute = 8 * 60 + slot * 20 + rng.randrange(10)
    return (f"DEP {minute // 60:02d}:{minute % 60:02d}  "
            f"{rng.choice(_TERMINI)}  P{rng.choice(_PLATFORMS)}")


def _schedule(rng):
    return [[f"STATION  {name}"] + [_departure(rng, i) for i in range(24)]
            for name in _STATIONS]


def inputs(seed):
    rng = Random(seed)
    sheets = _schedule(rng)
    local = []
    turnover = []
    for revision in range(16):
        if revision:
            page = rng.choice(sheets)
            slot = rng.randrange(len(page) - 1)
            if rng.randrange(2):
                # A platform reassignment keeps the time and destination.
                line = page[slot + 1]
                page[slot + 1] = line.rsplit("P", 1)[0] + "P" + rng.choice(_PLATFORMS)
            else:
                page[slot + 1] = _departure(rng, slot)
        local.append(tuple("\n".join(page) for page in sheets))
        turnover.append(tuple("\n".join(page) for page in _schedule(rng)))
    return {"local": tuple(local), "turnover": tuple(turnover)}


def _width(fields):
    destination, platform = fields
    text = destination + "  P" + platform
    narrow = text.count(" ") + text.count("I") + text.count("1")
    wide = text.count("W") + text.count("M")
    return 6 * len(text) - 3 * narrow + 2 * wide


def _priority(width):
    # Each width unit is one tenth of the chosen point size.
    return -(1800 // width)


def direct(payload):
    find = re.compile(_DEPARTURE).finditer
    by_priority = itemgetter(0)
    replies = []
    for sheets in payload:
        candidates = ((_priority(_width(match.groups())), page, match)
                      for page, sheet in enumerate(sheets) for match in find(sheet))
        picks = nlargest(_PROOFS, candidates, key=by_priority)
        replies.append(tuple((page, match.span(), match[0], -score)
                             for score, page, match in picks))
    return tuple(replies)


def integrated(engine, payload):
    search = engine.search(_DEPARTURE)
    proofs = engine.map(_width).then(_priority).top(_PROOFS)
    replies = []
    for sheets in payload:
        rows = tuple((page, hit) for page, hits in enumerate(search.apply(sheets))
                     for hit in hits)
        fields = tuple(hit.values[1:] for _, hit in rows)
        selected = []
        for pos in proofs.apply(fields):
            page, hit = rows[pos]
            size = -_priority(_width(fields[pos]))
            selected.append((page, hit.spans[0], hit.values[0], size))
        replies.append(tuple(selected))
    return tuple(replies)
