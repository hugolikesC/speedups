"""Category counts for a tile-major, indexed terrain image."""

from random import Random


_SIDE = 32
_AREA = _SIDE * _SIDE
_CATEGORY = bytes(value >> 3 for value in range(256))
_ZERO = (0,) * 32


def _histogram(labels):
    if not labels:
        return _ZERO
    return tuple(labels.count(i) for i in range(32))


def _scan(data):
    return _histogram(data.translate(_CATEGORY))


def _merge(left, right):
    return tuple(a + b for a, b in zip(left, right))


class _TileCounter:
    def __init__(self):
        self._stock = {}
        self._answer = _ZERO

    def apply(self, data):
        labels = data.translate(_CATEGORY)
        remaining = self._stock
        current = {}
        added = []
        for start in range(0, len(labels), _AREA):
            tile = labels[start:start + _AREA]
            current[tile] = current.get(tile, 0) + 1
            copies = remaining.get(tile, 0)
            if copies:
                remaining[tile] = copies - 1
            else:
                added.append(tile)
        self._stock = current

        # Counts left over from the previous image must be subtracted.
        lost = sum(len(tile) * n for tile, n in remaining.items() if n)
        if not added and not lost:
            return self._answer
        if lost + sum(map(len, added)) >= len(labels):
            self._answer = _histogram(labels)
        else:
            removed = b"".join(t * n for t, n in remaining.items() if n)
            gains = _histogram(b"".join(added))
            losses = _histogram(removed)
            self._answer = tuple(a + g - l for a, g, l in
                                 zip(self._answer, gains, losses))
        return self._answer


def special(scan, merge):
    """Use the known pixel format and additive histogram directly."""
    return _TileCounter()


def _tile(pick):
    # A meandering boundary between two materials with independent shading.
    left = pick(32)
    right = (left + 1 + pick(31)) % 32
    edge = 8 + pick(17)
    lines = []
    for _ in range(_SIDE):
        edge = max(1, min(_SIDE - 1, edge + pick(5) - 2))
        a = bytes([8 * left + pick(8)])
        b = bytes([8 * right + pick(8)])
        lines.append(a * edge + b * (_SIDE - edge))
    return b"".join(lines)


def _edit(grid, action, pick):
    width = len(grid[0])
    if action == "paint":
        row = grid[pick(len(grid))]
        x = pick(width)
        start = pick(_SIDE) * _SIDE + pick(_SIDE - 3)
        tile = row[x]
        ink = bytes([tile[start] ^ 0x80]) * 4
        row[x] = tile[:start] + ink + tile[start + 4:]
    elif action in ("swap", "copy"):
        i = pick(len(grid))
        j = (i + 1 + pick(len(grid) - 1)) % len(grid)
        span = 2 + pick(width - 2)
        x = pick(width - span + 1)
        region = slice(x, x + span)
        old = grid[i][region]
        grid[i][region] = grid[j][region]
        if action == "swap":
            grid[j][region] = old
    elif action == "roll":
        offset = 1 + pick(len(grid) - 1)
        grid[:] = grid[offset:] + grid[:offset]
    elif action == "pan":
        step = 1 + pick(2)
        for row in grid:
            del row[:step]
            row.extend(_tile(pick) for _ in range(step))
    elif action == "resize":
        if len(grid) == 4:
            grid.insert(pick(5), [_tile(pick) for _ in range(width)])
        else:
            del grid[pick(5)]
    elif action == "light":
        mask = 1 + pick(7)
        shades = bytes(i ^ mask for i in range(256))
        for row in grid:
            row[:] = [tile.translate(shades) for tile in row]


def _snapshot(grid):
    return b"".join(tile for row in grid for tile in row)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    width = 5 + pick(2)
    documents = []
    for _ in range(2):
        grid = [[_tile(pick) for _ in range(width)] for _ in range(4)]
        documents.append(_snapshot(grid))
        for _ in range(3):
            actions = ["paint", "paint", "swap", "copy", "roll", "pan",
                       "resize", "light"]
            while actions:
                _edit(grid, actions.pop(pick(len(actions))), pick)
                documents.append(_snapshot(grid))
        documents.append(_snapshot(grid))
    return {"terrain-tiles": (_scan, _merge, documents)}
