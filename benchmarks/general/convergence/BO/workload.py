"""Final typesetting cursor of a fragment in a two-column reference manual."""

from random import Random


_LABEL = 'Two-column pagination across facing pages'
_LINES = 60
_STRIDE = _LINES + 1
_COLUMN = 2 * _LINES
_PAGE = _COLUMN + 1
_CHAPTER = _PAGE + 1


def _advance(event, state):
    column, used = divmod(state, _STRIDE)
    if event == _CHAPTER:
        return 2 * _STRIDE
    if event == _PAGE:
        return (2 if column < 2 else 0) * _STRIDE
    next_top = ((column + 1) % 4) * _STRIDE
    if event == _COLUMN:
        return next_top

    height = 1 + event % _LINES
    room = _LINES - used
    if height <= room:
        return state + height
    if event >= _LINES or room < 2 or height < 4:
        return next_top + height
    # A split paragraph must leave at least two lines on each side.
    first_part = min(room, height - 2)
    return next_top + height - first_part


def _fragment(draw, size):
    stream = bytearray()
    # Fragments can start partway through a chapter.
    remaining = draw(440)
    while len(stream) < size:
        if remaining == 0:
            stream.append(_CHAPTER)
            remaining = 160 + draw(561)
            continue
        choice = draw(100)
        if choice < 65:
            # Body paragraph, usually a few lines.
            stream.append(1 + draw(7) + draw(8))
        elif choice < 78:
            # Short run of indivisible checklist entries.
            count = min(2 + draw(10), remaining, size - len(stream))
            for _ in range(count):
                stream.append(_LINES + draw(3))
            remaining -= count
            continue
        elif choice < 91:
            stream.append(_LINES + 3 + draw(18))    # Boxed note
        elif choice < 97:
            stream.append(_LINES + 19 + draw(41))   # Diagram
        else:
            stream.append(_COLUMN if draw(2) else _PAGE)
        remaining -= 1
    return bytes(stream)


def cases(seed):
    random = Random(seed).random

    def draw(bound):
        return int(random() * bound)

    def shuffle(items):
        for i in range(len(items) - 1, 0, -1):
            j = draw(i + 1)
            items[i], items[j] = items[j], items[i]

    states = range(4 * _STRIDE)
    table = tuple(bytes(_advance(event, s) for s in states)
                  for event in range(_CHAPTER + 1))
    # A mixture of passages, sections and longer runs of chapters.
    sizes = ([8 + draw(120) for _ in range(40)]
             + [200 + draw(600) for _ in range(48)]
             + [1000 + draw(2201) for _ in range(24)])
    shuffle(sizes)
    starts = [s for s in states if s % _STRIDE in (0, 1, 59, 60)]
    interior = [s for s in states if 2 <= s % _STRIDE <= 58]
    shuffle(interior)
    starts.extend(interior[:len(sizes) - len(starts)])
    shuffle(starts)
    histories = tuple((s, _fragment(draw, n)) for s, n in zip(starts, sizes))
    return {_LABEL: (table, histories)}


def special(label, table, histories):
    """A chapter opener always starts at the first column of a right page."""
    answers = []
    append = answers.append
    for state, events in histories:
        last = events.rfind(_CHAPTER)
        if last >= 0:
            state = table[_CHAPTER][state]
            events = events[last + 1:]
        for event in events:
            state = table[event][state]
        append(state)
    return tuple(answers)
