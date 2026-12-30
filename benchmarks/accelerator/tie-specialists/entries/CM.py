from heapq import nsmallest
from itertools import filterfalse
from operator import itemgetter


TITLE = "Service tiers and fixed-width print ticket keys"
IDEA = (
    "Visit service tiers in order until the prefix fills, using four digits for "
    "pickup minutes and two for sheet counts to compare ordinary tickets without "
    "a JSON decoder. Other JSON layouts need the full secondary callback, and a "
    "long prefix can require all three scans."
)
_PREFIX = '{"pickup_minute": '
_DIVIDER = ', "sheets": '


def _tiers(rows):
    yield list(filterfalse(itemgetter(0), rows))
    yield [row for row in rows if row[0] == 1]
    yield [row for row in rows if row[0] == 2]


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    remaining = len(rows) if limit is None else min(limit, len(rows))

    def ticket_key(row):
        text = row[2]
        if text.startswith(_PREFIX) and text[-1] == "}":
            minute, separator, sheets = text[len(_PREFIX):-1].partition(_DIVIDER)
            if separator and minute.isdecimal() and sheets.isdecimal():
                return minute.zfill(4) + sheets.zfill(2)
        return f"{secondary(row):06d}"

    result = []
    for tier in _tiers(rows):
        if not tier:
            continue
        if len(tier) == 1:
            result.extend(tier)
        elif remaining == 1:
            result.append(min(tier, key=ticket_key))
            break
        elif remaining * 16 < len(tier):
            result.extend(nsmallest(remaining, tier, key=ticket_key))
            break
        else:
            tier.sort(key=ticket_key)
            if len(tier) > remaining:
                result.extend(tier[:remaining])
                break
            result.extend(tier)
        remaining -= len(tier)
        if not remaining:
            break
    return tuple(result)
