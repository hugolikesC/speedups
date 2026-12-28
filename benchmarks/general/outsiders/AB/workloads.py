"""Ink separation previews for artwork moving between pages and press sheets."""

from random import Random


_BLACK = 8
_PROCESS = 15
_SPOT = 16
_VARNISH = 32
_ALL = 63
_ACCENTS = (1, 2, 3, 5, 6, _SPOT)
_PLATES = (1, 2, 4, _SPOT, _VARNISH)


def label():
    return ('Proof ink plates while editing facing pages of a product catalog',
            'Rearrange strips of product cards on crowded press sheets')


def _artwork(draw, count, crowded):
    boards = []
    labels = []
    masks = []

    def add(board, ink):
        labels.append(board)
        masks.append(ink)

    for board in range(1, count + 1):
        add(board, _BLACK)       # Folio
        add(board, _PROCESS)     # Banner
        cards = []
        for _ in range(20 + draw(9) if crowded else 3 + draw(6)):
            start = len(labels)
            add(board, _PROCESS)  # Photograph
            add(board, _BLACK)    # Description
            add(board, _BLACK)    # Price
            add(board, _ACCENTS[draw(len(_ACCENTS))])
            if draw(4) == 0:
                add(board, _VARNISH)
            cards.append(tuple(range(start, len(labels))))
        boards.append(cards)

    # Object creation order and stacking order are independent.
    ids = list(range(10000, 10000 + len(labels)))
    for i in range(len(ids) - 1, 0, -1):
        j = draw(i + 1)
        ids[i], ids[j] = ids[j], ids[i]
    return tuple(labels), tuple(zip(ids, masks)), boards


def _exchange(draw, boards, a, b, width):
    left, right = boards[a], boards[b]
    i = draw(len(left) - width + 1)
    j = draw(len(right) - width + 1)
    outgoing = left[i:i+width]
    incoming = right[j:j+width]
    left[i:i+width] = incoming
    right[j:j+width] = outgoing
    return (tuple((pos, b + 1) for card in outgoing for pos in card)
            + tuple((pos, a + 1) for card in incoming for pos in card))


def _catalog(draw):
    count = 40 + 4 * draw(3)
    initial, rows, boards = _artwork(draw, count, False)
    requests = []
    for _ in range(7):
        a = 2 * draw(count // 2)
        b = a + 1
        requests.append(((), a + 1, _ALL))
        requests.append(((), b + 1, _ALL))
        edits = _exchange(draw, boards, a, b, 1)
        plate = _PLATES[draw(len(_PLATES))]
        requests.append((edits, a + 1, plate))
        requests.append(((), b + 1, plate))
        requests.append(((), a + 1, _BLACK))
        requests.append(((), b + 1, _BLACK))
    return 'notify', initial, rows, tuple(requests)


def _press(draw):
    count = 8 + 2 * draw(3)
    initial, rows, boards = _artwork(draw, count, True)
    requests = []
    for mask in (_ALL, _PROCESS, _SPOT | _VARNISH):
        for a in range(count):
            b = (a + 1 + draw(count - 1)) % count
            edits = _exchange(draw, boards, a, b, 3 + draw(4))
            requests.append((edits, a + 1, mask))
    return 'notify', initial, rows, tuple(requests)


def cases(seed):
    random = Random(seed).random

    def draw(bound):
        return int(random() * bound)

    return {'ordinary': _catalog(draw), 'adverse': _press(draw)}


def special(payload):
    """Keep compact board numbers and search them in the document's paint order."""
    kind, initial, rows, requests = payload
    if kind != 'notify':
        raise ValueError('expected a plate preview')
    try:
        boards = bytearray(initial)
        find = boards.find
    except (ValueError, OverflowError):
        boards = list(initial)
        find = None
    out = []
    for edits, board, inks in requests:
        for i, new in edits:
            if find is not None and not 0 <= new <= 255:
                boards = list(boards)
                find = None
            boards[i] = new
        hits = []
        if find is not None:
            if 0 <= board <= 255:
                i = find(board)
                while i >= 0:
                    ref, mask = rows[i]
                    if mask & inks:
                        hits.append(ref)
                    i = find(board, i + 1)
        else:
            start = 0
            while True:
                try:
                    i = boards.index(board, start)
                except ValueError:
                    break
                ref, mask = rows[i]
                if mask & inks:
                    hits.append(ref)
                start = i + 1
        out.append(tuple(hits))
    return tuple(out)
