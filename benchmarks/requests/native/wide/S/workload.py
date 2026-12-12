"""Live contact sheet for a one-ink stencil editor."""

from math import isqrt
from random import Random
from struct import pack


# Inputs hold 48 masters, 32 group recipes and 512 individual layers.
_GROUP = 48 * 16
_CARD = _GROUP + 32 * 4
# Questions expose the masters, group previews, local layers and six properties.
_LOCAL = 48 + 32
_PROP = _LOCAL + 512
_COUNT = _PROP + 512 * 6
_MODES = ("add", "cut", "clip")


def _mix(base, layer, mode):
    if mode == "add":
        return base | layer
    if mode == "cut":
        return base & ~layer
    return base & layer


def _bounds(bits):
    if not bits:
        return None
    # Fold the sixteen rows together to get occupied columns.
    columns = bits | (bits >> 128)
    columns |= columns >> 64
    columns |= columns >> 32
    columns = (columns | (columns >> 16)) & 65535
    return bytes(((columns & -columns).bit_length() - 1,
                  ((bits & -bits).bit_length() - 1) // 16,
                  columns.bit_length(), (bits.bit_length() + 15) // 16))


def _compute(q, read, ask):
    if q < 48:
        return pack("<16H", *(read(q * 16 + y) for y in range(16)))
    if q < _LOCAL:
        pos = _GROUP + 4 * (q - 48)
        base = ask(read(pos))
        if not read(pos + 3):
            return base
        link = read(pos + 1)
        if link is None:
            return base
        bits = _mix(int.from_bytes(base, "little"), int.from_bytes(ask(link), "little"),
                    read(pos + 2))
        return bits.to_bytes(32, "little")
    if q < _PROP:
        pos = _CARD + 20 * (q - _LOCAL)
        dx, dy = read(pos + 16), read(pos + 17)
        if abs(dx) >= 16 or abs(dy) >= 16:
            return bytes(32)
        rows = [0] * 16
        for y in range(max(0, -dy), min(16, 16 - dy)):
            row = read(pos + y)
            rows[y + dy] = (row << dx) & 65535 if dx >= 0 else row >> -dx
        return pack("<16H", *rows)

    card, prop = divmod(q - _PROP, 6)
    face = q - prop
    if prop == 0:
        pos = _CARD + 20 * card
        base = ask(48 + card // 16)
        if not read(pos + 19):
            return base
        bits = _mix(int.from_bytes(base, "little"),
                    int.from_bytes(ask(_LOCAL + card), "little"), read(pos + 18))
        return bits.to_bytes(32, "little")
    if prop == 1:
        return _bounds(int.from_bytes(ask(face), "little"))
    if prop == 2:
        return int.from_bytes(ask(face), "little").bit_count()
    if prop in (3, 4):
        box = ask(face + 1)
        return 0 if box is None else box[prop - 1] - box[prop - 3]
    if not ask(face + 2):
        return "empty"
    box = ask(face + 1)
    return "edge" if 0 in box or 16 in box else "clear"


class _Sheet:
    """Invalidate by ownership, then rasterize on demand in 256-bit words."""

    def __init__(self, initial, count):
        self.data = list(initial)
        self.miss = object()  # None is a valid bounding box.
        self.answers = [self.miss] * count
        self.words = [None] * _PROP
        self.blank_card = (self.miss,) * 6
        self.blank_group = self.blank_card * 16
        repeat = ((1 << 256) - 1) // 65535
        self.keep = tuple(repeat * ((65535 << dx) & 65535 if dx >= 0 else 65535 >> -dx)
                          for dx in range(-15, 16))

    def _edit(self, edits):
        data, answers, miss = self.data, self.answers, self.miss
        masters, groups = set(), set()
        for slot, new in edits.items():
            old = data[slot]
            if type(old) is type(new) and old == new:
                continue
            data[slot] = new
            if slot < _GROUP:
                masters.add(slot // 16)
            elif slot < _CARD:
                groups.add((slot - _GROUP) // 4)
            else:
                i, field = divmod(slot - _CARD, 20)
                if field < 18:
                    answers[_LOCAL + i] = miss
                    self.words[_LOCAL + i] = None
                if field != 19 and not data[slot - field + 19]:
                    continue  # Visibility changes always invalidate the card.
                start = _PROP + 6 * i
                answers[start:start + 6] = self.blank_card
        if masters:
            for a in masters:
                answers[a] = miss
                self.words[a] = None
            # Any recipe changed in this batch is already in groups.
            for g in range(32):
                pos = _GROUP + 4 * g
                if data[pos] in masters or (data[pos + 3] and data[pos + 1] in masters):
                    groups.add(g)
        for g in groups:
            q = 48 + g
            old = self.words[q]
            if old is None:
                continue  # No group or card result could have been cached yet.
            self.words[q] = None
            if self._word(q) == old:
                continue  # The overlay can hide all changed master pixels.
            answers[q] = miss
            start = _PROP + 96 * g
            answers[start:start + 96] = self.blank_group

    def _word(self, q):
        bits = self.words[q]
        if bits is not None:
            return bits
        data = self.data
        if 48 <= q < _LOCAL:
            pos = _GROUP + 4 * (q - 48)
            base, link, mode, visible = data[pos:pos + 4]
            bits = self._word(base)
            if visible and link is not None:
                bits = _mix(bits, self._word(link), mode)
        else:
            pos = q * 16 if q < 48 else _CARD + 20 * (q - _LOCAL)
            bits = int.from_bytes(pack("<16H", *data[pos:pos + 16]), "little")
            if q >= _LOCAL:
                dx, dy = data[pos + 16:pos + 18]
                if abs(dx) >= 16 or abs(dy) >= 16:
                    bits = 0
                else:
                    shift = 16 * dy + dx
                    bits = (bits << shift if shift >= 0 else bits >> -shift) & self.keep[dx + 15]
        self.words[q] = bits
        return bits

    def _render(self, card):
        bits = self._word(48 + card // 16)
        pos = _CARD + 20 * card
        if self.data[pos + 19]:
            bits = _mix(bits, self._word(_LOCAL + card), self.data[pos + 18])
        box = _bounds(bits)
        if box is None:
            width, height, warning = 0, 0, "empty"
        else:
            width, height = box[2] - box[0], box[3] - box[1]
            warning = "edge" if 0 in box or 16 in box else "clear"
        start = _PROP + 6 * card
        self.answers[start:start + 6] = (
            bits.to_bytes(32, "little"), box, bits.bit_count(), width, height, warning)

    def apply(self, edits, requests):
        if edits:
            self._edit(edits)
        answers, miss = self.answers, self.miss
        out = []
        for q in requests:
            value = answers[q]
            if value is miss:
                if q < _PROP:
                    value = answers[q] = self._word(q).to_bytes(32, "little")
                else:
                    self._render((q - _PROP) // 6)
                    value = answers[q]
            out.append(value)
        return tuple(out)


def special(initial, count, compute):
    return _Sheet(initial, count)


def _stamp(draw, radius):
    """Rasterize a disk, diamond or square, sometimes hollow."""
    cx, cy = 5 + draw(6), 5 + draw(6)
    style, hollow = draw(3), draw(4) == 0
    for y in range(16):
        d = abs(y - cy)
        if d > radius:
            yield 0
            continue
        half = (isqrt(radius * radius - d * d), radius - d, radius)[style]
        lo, hi = max(0, cx - half), min(15, cx + half)
        if hollow and d < radius:
            yield (1 << lo) | (1 << hi)
        else:
            yield (1 << (hi + 1)) - (1 << lo)


def cases(seed: int):
    rand = Random(seed).random

    def draw(n):
        return (int(rand() * (1 << 53)) * n) >> 53

    data = []
    for a in range(48):
        data.extend(_stamp(draw, (5 if a < 16 else 2) + draw(3)))
    for g in range(32):
        data.extend((g % 16, 16 + g, _MODES[draw(2)], 1))
    for _ in range(512):
        data.extend(_stamp(draw, 2 + draw(3)))
        data.extend((draw(5) - 2, draw(5) - 2, _MODES[draw(3)], 1))
    initial, frames = tuple(data), []

    def emit(changes, page):
        frames.append((changes, page))
        for pos, value in changes.items():
            data[pos] = value

    for g in range(16):
        # Two collections of variants sharing a master, with a pinned comparison.
        left, right = _GROUP + g * 4, _GROUP + (g + 16) * 4
        a, b = g * 16 + draw(16), (g + 16) * 16 + draw(16)
        pa, pb = _CARD + 20 * a, _CARD + 20 * b
        pinned = _PROP + 6 * (((g - 1) % 16) * 16 + draw(16))
        page = tuple(_PROP + 6 * (16 * group + i) + k
                     for i in range(16) for group in (g, g + 16) for k in (0, 3, 4, 2, 5))
        page += (g, 48 + g, 64 + g, _LOCAL + a, _PROP + 6 * a + 1,
                 _PROP + 6 * b, _PROP + 6 * b + 1, pinned, pinned + 5)
        emit({}, page)

        # Paint on both selections and nudge a neighboring layer on each side.
        brush = {}
        for card in (a, b):
            row = _CARD + 20 * card + 6 + draw(3)
            x = 5 + draw(5)
            brush[row] = data[row] ^ (7 << x)
            brush[row + 1] = data[row + 1] ^ (3 << x)
            neighbor = (card // 16) * 16 + (card + 1) % 16
            dx = _CARD + 20 * neighbor + 16
            brush[dx] = data[dx] + 1
        emit(brush, page)
        emit({left + 3: 0, pb + 19: 0}, page)
        # The shared master changes live. Two hidden edits take effect on reveal.
        marks = {16 * g + 7: 0x300, 16 * data[left + 1] + 6: 0xC0, pb + 8: 0x3C0}
        emit({i: data[i] ^ mark for i, mark in marks.items()}, () if g % 4 == 0 else page)
        emit({left + 3: 1, pb + 19: 1}, page)
        swap = {left + 1: data[right + 1], right + 1: data[left + 1],
                left + 2: "clip", pa + 18: "cut" if data[pa + 18] == "add" else "add"}
        undo = {i: data[i] for i in swap}
        emit(swap, page)
        emit(undo, page)
    return {"stencil-contact-sheet": (initial, _COUNT, _compute, frames)}
