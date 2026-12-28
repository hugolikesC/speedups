"""Build display fragments from a plain-text parts catalog."""

from random import Random


def label():
    return ('Format parts catalog pages for three print layouts',
            'Format short index headings and occasional full product cards')


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(n * random())

    def catalog():
        text = bytearray()
        headings = []
        entries = []
        first = 1000 + pick(8000)
        for i in range(132 + pick(49)):
            if i:
                text.extend(b'\n\n')
            start = len(text)
            part = (b'Clip', b'Clamp', b'Sleeve', b'Collar', b'Clip & pad')[pick(5)]
            text.extend(b'%s %d' % (part, first + i))
            headings.append((start, len(text)))
            lower = 4 + pick(60)
            upper = lower + 2 + pick(9)
            length = 10 + pick(81)
            text.extend(b'\n%d mm < diameter < %d mm & length > %d mm'
                        % (lower, upper, length))
            entries.append((start, len(text)))
        return bytes(text), headings, entries

    table = [bytes((i,)) for i in range(256)]
    table[10] = b'<br>'
    table[38] = b'&amp;'
    table[60] = b'&lt;'
    table[62] = b'&gt;'
    table = tuple(table)

    text, _, entries = catalog()
    pages = []
    for size in (7 + pick(4), 13 + pick(6), 22 + pick(6)):
        for i in range(0, len(entries), size):
            last = min(i + size, len(entries)) - 1
            pages.append((entries[i][0], entries[last][1]))

    other, headings, cards = catalog()
    index = []
    for heading, card in zip(headings, cards):
        index.append(heading)
        if pick(8) == 0:
            index.append(card)
    return {'ordinary': (text, table, tuple(pages)),
            'adverse': (other, table, tuple(index))}


def _passes(table):
    """Order sparse replacements so later passes leave emitted bytes alone."""
    todo = {}
    for byte, word in enumerate(table):
        if len(word) == 1 and word[0] == byte:
            continue
        if len(todo) == 8:
            return None
        todo[byte] = word

    steps = []
    while todo:
        for byte, word in todo.items():
            if all(c == byte or c not in todo for c in word):
                break
        else:
            return None
        steps.append((bytes((byte,)), todo.pop(byte)))
    return steps


def special(payload):
    """Apply a few ordered native byte replacements to each requested slice."""
    source, table, windows = payload
    steps = _passes(table)
    if steps is None:
        lookup = table.__getitem__
        return tuple(b''.join(map(lookup, source[a:b])) for a, b in windows)

    replies = []
    for a, b in windows:
        piece = source[a:b]
        for before, after in steps:
            piece = piece.replace(before, after)
        replies.append(piece)
    return tuple(replies)
