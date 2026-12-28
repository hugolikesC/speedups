"""Merge a proposed tile map without changing terrain and building footprints."""

from itertools import compress
from random import Random


def label():
    return (
        "Restyle tiles along a brush stroke in a town map",
        "Restyle the whole town map except its outer border",
    )


def _plan(width, height, draw):
    # Streets divide lots. Each lot has ground cover and a roof rectangle.
    def tile(options):
        i = draw(len(options))
        return options[i:i + 1]

    rows = [bytearray(b"-" * width) for _ in range(height)]
    dx, dy = 10 + draw(6), 7 + draw(5)
    for y in range(0, height, dy):
        for x in range(0, width, dx):
            ground = tile(b"gspmd")
            roof = tile(b"HSTB")
            left = 1 + draw(3)
            right = dx - 1 - draw(3)
            top = 1 + draw(2)
            bottom = dy - draw(3)
            yard = b"|" + ground * (dx - 1)
            building = yard[:left] + roof * (right - left) + yard[right:]
            length = min(dx, width - x)
            for offset in range(1, min(dy, height - y)):
                tiles = building if top <= offset < bottom else yard
                rows[y + offset][x:x + length] = tiles[:length]
    return tuple(map(bytes, rows))


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    width, height = 128 + draw(49), 48 + draw(17)
    current = _plan(width, height, draw)
    proposed = _plan(width, height, draw)
    brush = []
    whole = []
    center = width // 4 + draw(width // 2)
    radius = 7 + draw(8)
    for y, (old, new) in enumerate(zip(current, proposed)):
        center = max(radius + 1, min(width - radius - 2, center + draw(7) - 3))
        if y == 0 or y == height - 1:
            stroke = interior = bytes(width)
        else:
            left, right = center - radius, center + radius + 1
            stroke = bytes(left) + b"\x01" * (right - left) + bytes(width - right)
            interior = b"\x00" + b"\x01" * (width - 2) + b"\x00"
        brush.append((old, new, stroke, None))
        whole.append((old, new, interior, None))
    return {"ordinary": ("proof", tuple(brush)), "adverse": ("proof", tuple(whole))}


def _tiles(rows):
    # One bit for uppercase, a different bit for lowercase, zero otherwise.
    classes = bytes(65) + b"\x01" * 26 + bytes(6) + b"\x02" * 26 + bytes(133)
    unpack = int.from_bytes
    answers = []
    for old, new, gate, _ in rows:
        if old == new or not (allowed := unpack(gate, "little")):
            answers.append(old)
            continue
        common = (unpack(old.translate(classes), "little")
                  & unpack(new.translate(classes), "little"))
        # The gate retains only bit zero of each byte, including after shifting.
        chosen = allowed & (common | (common >> 1))
        if not chosen:
            answers.append(old)
            continue
        a, b = unpack(old, "little"), unpack(new, "little")
        merged = a ^ ((a ^ b) & (chosen * 255))
        answers.append(merged.to_bytes(len(old), "little"))
    return tuple(answers)


def special(payload):
    tag, rows = payload
    if tag == "proof":
        return _tiles(rows)
    # Numeric jobs have different acceptance rules.
    answers = []
    for old, new, gate, info in rows:
        if old == new:
            answers.append(old)
            continue
        out = bytearray(old)
        positions = compress(range(len(old)), gate)
        if tag == "scan":
            for i in positions:
                if abs(new[i] - info[i]) < abs(old[i] - info[i]):
                    out[i] = new[i]
        elif tag == "order":
            stock, pack = info
            for i in positions:
                if new[i] <= stock[i] and new[i] % pack[i] == 0:
                    out[i] = new[i]
        else:
            raise ValueError(tag)
        answers.append(bytes(out))
    return tuple(answers)
