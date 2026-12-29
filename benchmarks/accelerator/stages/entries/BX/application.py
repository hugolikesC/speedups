"""Label selected pixels in a tiled artwork with their grid cells and extents."""

from functools import cache
from itertools import repeat
from operator import rshift


def label():
    return "Grid references for pixels in a tiled artwork"


def make(seed, n, k):
    if not n:
        return ()
    # The lower 16 seed bits pick a tile, the upper 14 pick a pixel in it.
    pixel, origin = divmod(seed - 1, 65536)
    start = (origin * 257) % 65536
    # Advance through the chosen tiles and move the sample within each tile.
    return tuple(
        ((start + i % k) % 65536) * 16384 + (pixel + 131 * i) % 16384
        for i in range(n)
    )


def prepare(item):
    """Four-digit tile key used by the artwork's tile catalogue."""
    return f"{item >> 14:04X}"


def _column(index):
    high, low = divmod(index, 26)
    return (chr(64 + high) if high else "") + chr(65 + low)


def _span(index):
    start = index * 128
    return f"{start:,}-{start + 127:,}"


def finish(value):
    row, column = divmod(int(value, 16), 256)
    return (f"Tile {value}  {_column(column)}{row + 1}  "
            f"X {_span(column)}  Y {_span(row)}")


def fast(items):
    if not items:
        return ()

    @cache
    def axis(index):
        # A coordinate can occur on either axis of many different tiles.
        return f"{index:02X}", _column(index), str(index + 1), _span(index)

    @cache
    def display(tile):
        high, _, row, y = axis(tile >> 8)
        low, column, _, x = axis(tile & 255)
        return f"Tile {high}{low}  {column}{row}  X {x}  Y {y}"

    return tuple(map(display, map(rshift, items, repeat(14))))
