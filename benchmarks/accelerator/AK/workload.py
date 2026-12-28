"""Shading requests from three views of an isometric terrain editor."""

from functools import cache
from math import isqrt
from random import Random


def label():
    return "Isometric terrain editor shade palette"


def score(item):
    """Diffuse brightness in units of 1/256, with a fixed light direction."""
    nw = item & 255
    ne = (item >> 8) & 255
    se = (item >> 16) & 255
    sw = (item >> 24) & 255

    # Average the opposite edge slopes. The tile side is eight height units.
    nx = nw + sw - ne - se
    ny = nw + ne - sw - se
    dot = nx + ny + 32  # (nx, ny, 16) dotted with (1, 1, 2)
    if dot <= 0:
        return 0
    squared_lengths = 6 * (nx * nx + ny * ny + 256)
    return isqrt((dot * dot << 16) // squared_lengths)


def post(value):
    """Map diffuse brightness to a four-bit shade, saturating at full light."""
    return min(15, value >> 4)


def special(payload):
    """Share full requests and equivalent slopes within this edit session."""
    _, frames = payload
    # For lit tiles, -15 <= NW-SE <= 255 and 0 <= abs(NE-SW) <= 255.
    shades = bytearray(b"\xff") * (271 * 256)

    @cache
    def shade(tile):
        a = (tile & 255) - ((tile >> 16) & 255)
        light = a + 16
        if light <= 0:
            return 0
        b = abs(((tile >> 8) & 255) - ((tile >> 24) & 255))
        key = ((a + 15) << 8) + b
        value = shades[key]
        if value == 255:
            value = isqrt((light * light << 8) // (3 * (a * a + b * b + 128)))
            if value > 15:
                value = 15
            shades[key] = value
        return value

    return tuple(tuple(map(shade, items)) for _, items in frames)


def _terrain(draw, width, height, pitch, relief):
    """Interpolate a coarse grid of elevation controls to shared tile corners."""
    controls = [[112 + draw(2 * relief + 1) - relief
                 for _ in range(width // pitch + 2)]
                for _ in range(height // pitch + 2)]
    grid = []
    for y in range(height + 1):
        j, dy = divmod(y, pitch)
        row = []
        for x in range(width + 1):
            i, dx = divmod(x, pitch)
            north = (pitch - dx) * controls[j][i] + dx * controls[j][i + 1]
            south = (pitch - dx) * controls[j + 1][i] + dx * controls[j + 1][i + 1]
            row.append(((pitch - dy) * north + dy * south) // (pitch * pitch))
        grid.append(row)
    return grid


def _view(grid, x, y, width, height):
    tiles = []
    for row in range(y, y + height):
        top, bottom = grid[row], grid[row + 1]
        for col in range(x, x + width):
            tiles.append(top[col] | (top[col + 1] << 8) |
                         (bottom[col + 1] << 16) | (bottom[col] << 24))
    return tuple(tiles)


def _edit(grid, pin, x, y, cx, cy, radius, sign):
    # A tapered brush adjusts shared vertices, including those on cell edges.
    for dy in range(-radius, radius + 1):
        reach = radius - abs(dy)
        for dx in range(-reach, reach + 1):
            weight = reach + 1 - abs(dx)
            h = grid[cy + dy][cx + dx] + sign * weight
            grid[cy + dy][cx + dx] = min(255, max(0, h))
    canvas = _view(grid, x, y, 14, 10)
    r = radius + 1
    detail = _view(grid, cx - r, cy - r, 2 * r, 2 * r)
    return (), pin + canvas + detail


def _sculpt(draw):
    grid = _terrain(draw, 32, 24, 4, 12)
    pin = _view(grid, 7, 6, 8, 6)
    frames = []
    for stroke in range(4):
        sign = 1 if draw(2) else -1
        radius = 1 + draw(2)
        for step in range(7):
            x, y = 4 + len(frames) // 4, 4 + stroke // 2
            cx = x + (4 + step if stroke % 2 == 0 else 10 - step)
            cy = y + 3 + stroke
            frames.append(_edit(grid, pin, x, y, cx, cy, radius, sign))
    return (), tuple(frames)


def _inspect(draw):
    grid = _terrain(draw, 84, 40, 2, 36)
    frames = []
    for column in range(6):
        x = 14 * column
        pin = _view(grid, x + 3, 2, 8, 6)
        for page in range(4):
            y = 10 * page
            cx, cy = x + 3 + draw(9), y + 3 + draw(5)
            frames.append(_edit(grid, pin, x, y, cx, cy, 1 + draw(2),
                                1 if draw(2) else -1))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)

    def draw(count):
        return int(rng.random() * count)

    return {"ordinary": _sculpt(draw), "adverse": _inspect(draw)}
