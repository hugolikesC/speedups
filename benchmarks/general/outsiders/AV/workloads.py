"""Prefix positions in an editable modular retail display."""

from random import Random


_BLOCK = 16


def label():
    return ("Review grouped product facings on 40-slot shelves",
            "Preview and undo lead promotions on a continuous display")


def _sections(draw):
    # Width per package stays fixed for this plan. A run of identical packages
    # is a single product group with no divider inside the group.
    units = []
    widths = []
    sections = []
    for group in range(8):
        if group:
            units.append(0)
            widths.append(0)
        first = len(widths)
        for _ in range(12 + draw(9)):
            unit = 2 + draw(6)
            units.append(unit)
            widths.append(unit * (1 + draw(3)))
        sections.append((first, len(widths)))

    events = [len(widths)]
    for review in range(15):
        first, end = sections[draw(len(sections))]
        count = 2 + draw(3)
        start = first + draw(end - first - count + 1)
        events.append(start)
        for i in range(start, start + count):
            events.append((i, units[i] * (1 + draw(4))))
        events.append(end)
        if review % 3 == 2:
            events.append(len(widths))
    return "wrap", tuple(widths), tuple(events)


def _promotions(draw):
    # One uninterrupted run of boxed goods. Try a bigger display for each
    # candidate range, review a sign position and the end, then restore it.
    widths = tuple(6 + draw(5) for _ in range(128 + draw(24)))
    n = len(widths)
    events = [n]
    for _ in range(9):
        start = draw(n // 4)
        stop = start + 2 + draw(5)
        for i in range(start, stop):
            events.append((i, widths[i] * (2 + draw(2))))
        events.append(n // 2 + draw(n // 4))
        events.append(n)
        for i in range(start, stop):
            events.append((i, widths[i]))
        events.append(n)
    return "wrap", widths, tuple(events)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    return {"ordinary": _sections(draw), "adverse": _promotions(draw)}


def _pack(widths, start, end, occupied):
    shelves = 0
    for width in widths[start:end]:
        if width == 0:
            shelves += 1
            occupied = 0
        elif occupied == 0:
            occupied = width
        elif occupied + width < 40:
            occupied += width + 1
        else:
            shelves += 1
            occupied = width
    return shelves, occupied


def special(payload):
    """Cache each complete block's relative motion by incoming shelf occupancy."""
    tag, initial, events = payload
    if tag != "wrap":
        raise ValueError(tag)
    widths = list(initial)
    blocks = [{} for _ in range(len(widths) // _BLOCK)]
    answers = []
    for event in events:
        if type(event) is not int:
            index, width = event
            if widths[index] != width:
                widths[index] = width
                block = index // _BLOCK
                if block < len(blocks):
                    blocks[block].clear()
            continue

        shelf = occupied = 0
        full, tail = divmod(event, _BLOCK)
        for block in range(full):
            table = blocks[block]
            motion = table.get(occupied)
            if motion is None:
                start = block * _BLOCK
                motion = _pack(widths, start, start + _BLOCK, occupied)
                table[occupied] = motion
            advance, occupied = motion
            shelf += advance
        if tail:
            advance, occupied = _pack(widths, event - tail, event, occupied)
            shelf += advance
        answers.append((shelf, occupied))
    return tuple(answers)
