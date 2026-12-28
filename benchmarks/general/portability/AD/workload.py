"""Locate the first printed listing for each advertiser in a proof queue."""

from random import Random


def project(row):
    return row[4]


def special(rows, requests):
    first = {}
    for index, row in enumerate(rows):
        first.setdefault(row[4], index)
    return tuple(first.get(code, -1) for code in requests)


def _shuffle(values, draw):
    items = list(values)
    for right in range(len(items) - 1, 0, -1):
        left = draw(right + 1)
        items[left], items[right] = items[right], items[left]
    return items


def _layout(sections):
    rows = []
    column = 0
    for section, listings in enumerate(sections, 1):
        top = 0
        for minus_tier, code in sorted(listings):
            tier = -minus_tier
            height = 1 << tier
            if top + height > 32:
                column += 1
                top = 0
            rows.append((1 + column // 2, column % 2, top, height, code, section, tier))
            top += height
        column += 1  # Each subject starts in a fresh column.
    return tuple(rows)


def _edition(draw, plans, late_proof):
    # Each of 16 subjects has 16 primary advertisers. Unused booking
    # numbers belong to withdrawn entries still on the proof desk.
    numbers = _shuffle(range(10000, 10288), draw)
    sections = [[] for _ in range(16)]
    last_local = []
    for primary in range(16):
        for slot, tier in enumerate(plans):
            code = numbers[16 * primary + slot]
            listing = (-tier, code)
            sections[primary].append(listing)
            if tier:
                others = (j for j in range(16) if j != primary)
                for j in _shuffle(others, draw)[:(1 << tier) - 1]:
                    sections[j].append(listing)
            elif primary >= 10:
                last_local.append(code)

    if late_proof:
        tickets = last_local + numbers[256:280]
    else:
        tickets = _shuffle(numbers[:256], draw)[:45] + numbers[256:259]
    return _layout(sections), tuple(_shuffle(tickets, draw))


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    standard = (0,) * 10 + (1,) * 4 + (2, 3)
    expanded = (0,) * 4 + (1,) * 4 + (2,) * 4 + (3,) * 4
    return {
        "ordinary": _edition(draw, standard, False),
        "adverse": _edition(draw, expanded, True),
    }
