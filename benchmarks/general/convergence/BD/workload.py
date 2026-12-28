"""Locate the cursor after flowing fixed-width text through pocket-sized pages."""

from random import Random


WIDTH = 24
HEIGHT = 10
TAB_WIDTH = 4
STRIDE = WIDTH + 1
GLYPH = 0
TAB = 1
NEWLINE = 2
PAGE = 3


def _table():
    glyph, tab, newline = bytearray(), bytearray(), bytearray()
    for row in range(HEIGHT):
        base = row * STRIDE
        following = ((row + 1) % HEIGHT) * STRIDE
        for used in range(STRIDE):
            newline.append(following)
            if used == WIDTH:
                glyph.append(following + 1)
                tab.append(following + TAB_WIDTH)
            else:
                glyph.append(base + used + 1)
                tab.append(base + (used // TAB_WIDTH + 1) * TAB_WIDTH)
    return bytes(glyph), bytes(tab), bytes(newline), bytes(HEIGHT * STRIDE)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    histories = []
    for _ in range(40):
        initial = draw(HEIGHT * STRIDE)
        events = bytearray()
        for section in range(1 + draw(3)):
            if section:
                events.append(PAGE)
                events.extend(bytes(8 + draw(15)))  # title
                events.extend((NEWLINE, NEWLINE))

            # Complete the current paragraph or list before ending a section.
            target = len(events) + 830 + draw(950)
            first = True
            while len(events) < target:
                if not first:
                    events.extend((NEWLINE, NEWLINE))
                first = False
                if draw(5) == 0:
                    for line in range(3 + draw(4)):
                        if line:
                            events.append(NEWLINE)
                        events.extend(bytes(2 + draw(8)))  # label
                        events.append(TAB)
                        events.extend(bytes(3 + draw(15)))  # value
                else:
                    events.extend(bytes(64 + draw(167)))  # prose including spaces
        histories.append((initial, bytes(events)))

    return {"Pocket reference pagination with tabs and page breaks":
            (_table(), tuple(histories))}


def _extent(used, line, tab):
    # The tab grid repeats exactly on every display row.
    if TAB not in line:
        return used + len(line)
    runs = line.split(tab)
    tail = runs.pop()
    for run in runs:
        used = ((used + len(run)) // TAB_WIDTH + 1) * TAB_WIDTH
    return used + len(tail)


def special(label, table, histories):
    tab, newline, page = bytes((TAB,)), bytes((NEWLINE,)), bytes((PAGE,))
    answers = []
    for initial, events in histories:
        start = events.rfind(page) + 1
        row, used = divmod(table[PAGE][initial] if start else initial, STRIDE)
        lines = events[start:].split(newline)
        last = lines.pop()
        for line in lines:
            cells = _extent(used, line, tab)
            # A newline closes at least one row, including an empty one.
            row += (cells + WIDTH - 1) // WIDTH if cells else 1
            used = 0

        cells = _extent(used, last, tab)
        if cells:
            # Filling the last column does not itself start a new row.
            wraps, col = divmod(cells - 1, WIDTH)
            row += wraps
            used = col + 1
        answers.append((row % HEIGHT) * STRIDE + used)
    return tuple(answers)
