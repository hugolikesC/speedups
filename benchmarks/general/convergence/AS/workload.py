"""Find the continuation cursor after paginating two-column technical copy."""

from random import Random


_LABEL = "Two-column document continuation after layout edits"
_LINES = 56
_STRIDE = _LINES + 1
_HEIGHTS = (1, 2, 4, 6, 12)
_LINE, _PARAGRAPH, _HEADING, _TABLE, _FIGURE, _COLUMN, _PAGE = (0, 1, 2, 3, 4, 5, 6)


def _place(event, state):
    if event == _PAGE:
        return 0
    column, used = divmod(state, _STRIDE)
    if event == _COLUMN:
        return (1 - column) * _STRIDE
    height = _HEIGHTS[event]
    gap = int(used > 0 and event != _LINE)
    if used + gap + height > _LINES:
        return (1 - column) * _STRIDE + height
    return state + gap + height


def _flow(size, chapters, draw):
    # A fragment can begin or end inside a paragraph. Each code is atomic.
    events = bytearray(_LINE for _ in range(draw(4)))
    while len(events) < size:
        if events:
            if chapters and draw(10) == 0:
                events.append(_PAGE)
            elif draw(14) == 0:
                events.append(_COLUMN)
        events.append(_HEADING)
        events.extend(bytes(draw(5)))
        for _ in range(3 + draw(10)):
            events.append(_PARAGRAPH)
            events.extend(bytes(draw(7)))
            item = draw(16)
            if item == 0:
                events.append(_TABLE)
            elif item == 1:
                events.append(_FIGURE)
    return bytes(events[:size])


def cases(seed):
    rand = Random(seed).random

    def draw(n):
        return int(rand() * n)

    table = tuple(bytes(_place(code, s) for s in range(2 * _STRIDE))
                  for code in range(_PAGE + 1))
    # Short insertions, section drafts, then three large document flows.
    jobs = [(draw(16), False) for _ in range(48)]
    jobs.extend((64 + draw(480), bool(draw(2))) for _ in range(13))
    jobs.extend((11520 + draw(8000), chapters) for chapters in (True, False, True))
    histories = []
    while jobs:
        size, chapters = jobs.pop(draw(len(jobs)))
        start = draw(10)
        if start < 5:
            state = 0
        elif start < 7:
            state = _STRIDE
        else:
            state = draw(2) * _STRIDE + 1 + draw(_LINES)
        histories.append((state, _flow(size, chapters, draw)))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """A hard page break starts an empty left column for every prior cursor."""
    results = []
    for state, events in histories:
        last = events.rfind(_PAGE)
        if last >= 0:
            state = 0
            events = events[last + 1:]
        for code in events:
            state = table[code][state]
        results.append(state)
    return tuple(results)
