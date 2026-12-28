"""Highlight the three waiting render passes most at risk of missing review."""

import re
from bisect import bisect_right
from itertools import accumulate
from operator import itemgetter
from random import Random


_PATTERN = (
    r"^WAIT (SQ[0-9]{3}-SH[0-9]{3}-[a-z]{2,10}-v[0-9]{2}) "
    r"frames=([0-9]{4})-([0-9]{4}) sample=([1-9][0-9]{0,2})s "
    r"slots=([1-9][0-9]?) due=([0-9]{1,3})m$"
)
_COUNT = 3


def label():
    return "Render passes at risk of missing animation review"


def _late_seconds(fields):
    first, last, sample, slots, due = map(int, fields)
    waves = (last - first + slots) // slots
    return waves * sample - 60 * due


def _review_band(seconds):
    return (seconds + 299) // 300


def direct(payload):
    pattern = re.compile(_PATTERN, re.MULTILINE)
    by_band = itemgetter(0)
    replies = []
    for documents in payload:
        candidates = []
        for sheet, text in enumerate(documents):
            for match in pattern.finditer(text):
                band = _review_band(_late_seconds(match.group(2, 3, 4, 5, 6)))
                candidates.append((band, sheet, match))
        candidates.sort(key=by_band, reverse=True)
        replies.append(tuple((sheet, match.span(), match[1])
                             for _, sheet, match in candidates[:_COUNT]))
    return tuple(replies)


def integrated(engine, payload):
    search = engine.search(_PATTERN, re.MULTILINE)
    rank = engine.map(_late_seconds).then(_review_band).top(_COUNT)
    replies = []
    for documents in payload:
        sheets = search.apply(documents)
        # Only the five numeric captures can affect the scheduling decision.
        items = tuple(hit.values[2:] for sheet in sheets for hit in sheet)
        winners = rank.apply(items)

        # Convert the winning flat positions to locations in this revision.
        offsets = tuple(accumulate(map(len, sheets), initial=0))
        chosen = []
        for position in winners:
            sheet = bisect_right(offsets, position) - 1
            hit = sheets[sheet][position - offsets[sheet]]
            chosen.append((sheet, hit.spans[0], hit.values[1]))
        replies.append(tuple(chosen))
    return tuple(replies)


_NOTES = ("Check colour continuity", "Compare against the previous cut",
          "New background art", "Review camera motion", "Check edge highlights")


def _pick(rng, choices):
    return choices[int(rng.random() * len(choices))]


def _sheet(rng, sequence):
    rows = []
    due = _pick(rng, (10, 15, 20, 25, 30))
    for shot in range(10, 61, 10):
        end = 1000 + _pick(rng, (48, 72, 96, 120, 144, 192))
        for layer in ("paint", "light", "shadow"):
            status = "WAIT" if layer == "paint" else _pick(rng, ("WAIT", "WAIT", "HOLD", "DONE"))
            name = f"SQ{sequence:03d}-SH{shot:03d}-{layer}"
            version = _pick(rng, range(1, 13))
            sample = _pick(rng, (8, 12, 15, 24, 30, 45))
            slots = _pick(rng, (2, 4, 6, 8))
            rows.append((status, name, version, end, sample, slots, due))
    return [_pick(rng, _NOTES), rows]


def _export(sheet):
    note, rows = sheet
    lines = ["Review note - " + note]
    for status, name, version, end, sample, slots, due in rows:
        lines.append(f"{status} {name}-v{version:02d} frames=1001-{end} "
                     f"sample={sample}s slots={slots} due={due}m")
    return "\n".join(lines) + "\n"


def _revise(rng, sheet):
    if rng.random() < 0.2:
        sheet[0] = _pick(rng, _NOTES)
        return
    rows = sheet[1]
    i = int(rng.random() * len(rows))
    status, name, version, end, sample, slots, due = rows[i]
    if status == "WAIT" and rng.random() < 0.4:
        status = "RUN"
    else:
        status = "WAIT"
        version += 1
        sample = _pick(rng, range(8, 46))
        slots = _pick(rng, (2, 4, 6, 8))
    rows[i] = (status, name, version, end, sample, slots, due)


def inputs(seed):
    rng = Random(seed)
    base = _pick(rng, range(1, 900))
    board = [_sheet(rng, base+i) for i in range(5)]
    local = []
    for revision in range(18):
        if revision:
            _revise(rng, _pick(rng, board))
        local.append(tuple(map(_export, board)))
    turnover = []
    for batch in range(18):
        turnover.append(tuple(_export(_sheet(rng, base+5+batch*5+i)) for i in range(5)))
    return {"local": tuple(local), "turnover": tuple(turnover)}
