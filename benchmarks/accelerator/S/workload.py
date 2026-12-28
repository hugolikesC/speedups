"""Two-seat tile ribbons, with late turn records and signed match awards."""

from random import Random


_BOARD = (1 << 24) - 1
_LANES = _BOARD // 3                       # Low bit of each two-bit turn.
_OCCUPIED = _LANES | (_LANES << 24)
_PAIRS = (_LANES >> 2) | ((_LANES >> 2) << 24)
_TRIPLES = (_LANES >> 4) | ((_LANES >> 4) << 24)


def label():
    return "Tile ribbon match results"


def _points(board):
    older = previous = total = 0
    while board:
        tile = board & 3
        if tile:
            total += 1
            if tile == previous:
                total += 1
            elif older and previous and older != tile and older != previous:
                total += 1
        older, previous = previous, tile
        board >>= 2
    return total


def score(item):
    return _points(item & _BOARD) - _points((item >> 24) & _BOARD)


def post(value):
    if value > 0:
        return 3 if value >= 4 else 2
    if value < 0:
        return -3 if value <= -4 else -2
    return 0


def _margin(item):
    # Mark each occupied turn in its low bit. Fold both bits of a
    # difference into that bit to test equality with the next tile.
    live = (item | (item >> 1)) & _OCCUPIED
    diff = item ^ (item >> 2)
    pairs = _PAIRS & ~(diff | (diff >> 1))
    # Three nonzero codes from {1, 2, 3} XOR to zero iff all differ.
    parity = diff ^ (item >> 4)
    triples = _TRIPLES & ~(parity | (parity >> 1))
    if live == _OCCUPIED:
        # All tiles are present, so the two placement totals cancel.
        marks = pairs | triples
    else:
        # A pair starting on a tile has a second tile by equality. For
        # triples also check both later slots. Bonuses cannot coincide.
        bonuses = live & (pairs | (triples & (live >> 2) & (live >> 4)))
        marks = live | (bonuses << 1)
    return (marks & _BOARD).bit_count() - (marks >> 24).bit_count()


class _Awards(dict):
    __slots__ = ()

    def __missing__(self, item):
        award = post(_margin(item))
        self[item] = award
        return award


def special(payload):
    _, frames = payload
    replies = []
    prior = memo = None
    for _, items in frames:
        if items == prior:
            result = replies[-1]
        else:
            # The overlap sample controls admission only. Every returned
            # value still uses an exact item key or a fresh calculation.
            if memo is None and prior is not None and (
                items[0] == prior[0] or items[-1] == prior[-1]
                or items[len(items) // 2] in prior
            ):
                memo = _Awards(zip(prior, replies[-1]))
            if memo is None:
                result = tuple(map(post, map(_margin, items)))
            else:
                before = len(memo)
                result = tuple(map(memo.__getitem__, items))
                if 2 * (len(memo) - before) > len(items):
                    memo = None
                elif len(memo) > 4 * len(items):
                    memo = _Awards(zip(items, result))
        replies.append(result)
        prior = items
    return tuple(replies)


def _board(rng):
    tiles = [1, 2, 3] * 4
    rng.shuffle(tiles)
    return sum(tile << (2 * i) for i, tile in enumerate(tiles))


def _live(rng):
    # One missing turn per seat, restored in incoming reporting batches.
    rows, pending = [], []
    for table in range(192):
        row = _board(rng) | (_board(rng) << 24)
        for seat in (0, 24):
            shift = seat + 2 * rng.randrange(12)
            tile = row & (3 << shift)
            pending.append((table, tile))
            row ^= tile
        rows.append(row)
    rng.shuffle(pending)
    frames = [((), tuple(rows))]
    for start in range(0, len(pending), 12):
        for table, tile in pending[start:start + 12]:
            rows[table] |= tile
        frames.append(((), tuple(rows)))
    return (), tuple(frames)


def _archive(rng):
    frames = []
    for _ in range(32):
        size = rng.randrange(144, 225)
        rows = tuple(_board(rng) | (_board(rng) << 24) for _ in range(size))
        frames.append(((), rows))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _live(rng), "adverse": _archive(rng)}
