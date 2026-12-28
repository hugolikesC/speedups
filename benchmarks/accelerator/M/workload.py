"""Paper quotes for complete print runs of books with 16-page signatures."""

from functools import cache
from itertools import repeat
from operator import rshift
from random import Random


def label():
    return "Book series proof edits and print run paper orders"


def _ticket(pages, copies):
    return (copies << 12) | (pages - 1)


def _quantities(rng):
    first = rng.randrange(10, 80) * 100
    step = rng.choice((25, 50, 100, 250))
    return tuple(first + i * step for i in range(rng.randint(19, 26)))


def _proofs(rng):
    pages = [rng.randint(144, 600) for _ in range(rng.randint(7, 9))]
    quantities = [_quantities(rng) for _ in pages]
    frames = []
    for revision in range(32):
        if revision:
            if revision % 5 == 0:
                # A shared introduction is typeset for the whole series.
                change = rng.choice((-4, -2, 2, 4))
                pages = [p + change for p in pages]
            else:
                title = rng.randrange(len(pages))
                pages[title] += rng.choice((-2, -1, 1, 2))
            if revision % 7 == 0:
                # New demand estimates change the quote grid for one title.
                quantities[rng.randrange(len(pages))] = _quantities(rng)
        items = tuple(_ticket(p, c) for p, grid in zip(pages, quantities) for c in grid)
        frames.append(((), items))
    return (), tuple(frames)


def _quotes(rng):
    frames = []
    for _ in range(32):
        items = []
        for _ in range(rng.randint(36, 46)):
            pages = rng.randint(64, 960)
            first = rng.randint(200, 30000)
            step = rng.choice((100, 250, 500, 1000))
            for j in range(rng.randint(3, 5)):
                items.append(_ticket(pages, first + step * j))
        frames.append(((), tuple(items)))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _proofs(rng), "adverse": _quotes(rng)}


def score(item):
    """Sheets for sellable copies, press setup and pooled spoilage."""
    copies = item >> 12
    forms = (item & 4095) // 16 + 1
    net = copies * forms
    return net + 32 * forms + (net + 39) // 40


def post(value):
    """Whole 500-sheet reams for this quote."""
    return (value + 499) // 500


def _reams(key):
    # Drop the position within a signature. Collapse the two ceilings.
    forms = (key & 255) + 1
    copies = key >> 8
    return (forms * (41 * copies + 1280) + 19999) // 20000


def _overlap(a, b):
    # Any aligned agreement is a hint to try reuse. XOR below 16 means
    # only the four discarded bits can differ at this position.
    return ((a[0] ^ b[0]) < 16 or (a[-1] ^ b[-1]) < 16
            or (a[len(a) // 2] ^ b[len(b) // 2]) < 16)


def special(payload):
    """Quote one frame at a time with exact key and whole-frame reuse."""
    _, frames = payload
    quote = cache(_reams)
    previous_items = previous_keys = None
    answers = []
    for _, items in frames:
        keys = map(rshift, items, repeat(4))
        if previous_items is not None and not _overlap(items, previous_items):
            # Unrelated jobs can skip both the dictionary and the key tuple.
            row = tuple(map(_reams, keys))
            previous_keys = None
        else:
            keys = tuple(keys)
            if keys != previous_keys:
                row = tuple(map(quote, keys))
                previous_keys = keys
            else:
                row = answers[-1]
        answers.append(row)
        previous_items = items
    return tuple(answers)
