"""A two-layer pixel icon, magnified editing pane and live 8x8 preview."""
from itertools import chain
from operator import itemgetter
from random import Random


# Input slots. Both 16x16 layers store an index 0..15 or None for transparency.
_OVERLAY, _PALETTES = 256, 512
_THEME, _SHOW, _TURN, _MIRROR = 544, 545, 546, 547
# Questions. Active colors precede source pixels, display pixels and thumbnail.
_SOURCE, _DISPLAY, _THUMB, _COUNT = 16, 272, 528, 592


def _average(a, b, c, d):
    # Half-up channel means. Separate green so that red and blue have room
    # to accumulate four samples without any carry between channels.
    rb = (a & 0xff00ff) + (b & 0xff00ff) + (c & 0xff00ff) + (d & 0xff00ff) + 0x20002
    g = (a & 0xff00) + (b & 0xff00) + (c & 0xff00) + (d & 0xff00) + 0x200
    return ((rb >> 2) & 0xff00ff) | ((g >> 2) & 0xff00)


def _compute(q, read, ask):
    if q < _SOURCE:
        return read(_PALETTES + 16 * read(_THEME) + q)
    if q < _DISPLAY:
        p = q - _SOURCE
        ink = read(_OVERLAY + p) if read(_SHOW) else None
        if ink is None:
            ink = read(p)
        return None if ink is None else ask(ink)
    if q < _THUMB:
        y, x = divmod(q - _DISPLAY, 16)
        turn = read(_TURN)
        if turn == 1:
            y, x = 15 - x, y
        elif turn == 2:
            y, x = 15 - y, 15 - x
        elif turn == 3:
            y, x = x, 15 - y
        if read(_MIRROR):
            x = 15 - x
        return ask(_SOURCE + 16 * y + x)

    row, col = divmod(q - _THUMB, 8)
    p = _DISPLAY + 32 * row + 2 * col
    a, b, c, d = ask(p), ask(p + 1), ask(p + 16), ask(p + 17)
    if a is None or b is None or c is None or d is None:
        matte = ask(0)
        a = matte if a is None else a
        b = matte if b is None else b
        c = matte if c is None else c
        d = matte if d is None else d
    return _average(a, b, c, d)


def _permutations(side, start):
    square = [range(i, i + side) for i in range(start, start + side * side, side)]
    for mirror in (0, 1):
        rows = [row[::-1] if mirror else row for row in square]
        for _ in range(4):
            yield tuple(chain.from_iterable(rows))
            rows = list(zip(*reversed(rows)))


class _Canvas:
    def __init__(self, initial):
        self.data = list(initial)
        # A plane stores 16 colors, 256 source pixels and 64 canonical averages.
        # There are four selectable views of the current inputs, one for each
        # combination of theme and overlay visibility.
        self.planes = [[None] * 336 for _ in range(4)]
        self.dirty = [set(range(64)) for _ in range(4)]
        self.inks = [[0] * 64 for _ in range(4)]
        fixed = tuple(range(_DISPLAY))
        self.maps = [fixed + pixels + thumb for pixels, thumb in
                     zip(_permutations(16, _SOURCE), _permutations(8, _DISPLAY))]

    def _repair(self, which):
        data, plane = self.data, self.planes[which]
        theme, show = divmod(which, 2)
        base = _PALETTES + theme * 16
        colors = data[base:base + 16]
        plane[:16] = colors
        inks = self.inks[which]
        mask = 0

        def paint(p):
            nonlocal mask
            idx = data[_OVERLAY + p] if show else None
            if idx is None:
                idx = data[p]
            # Transparent pixels depend on ink zero through the matte.
            mask |= 1 << (idx or 0)
            color = None if idx is None else colors[idx]
            plane[_SOURCE + p] = color
            return colors[0] if color is None else color

        for tile in self.dirty[which]:
            mask = 0
            p = 32 * (tile // 8) + 2 * (tile % 8)
            plane[_DISPLAY + tile] = _average(paint(p), paint(p + 1), paint(p + 16), paint(p + 17))
            inks[tile] = mask
        self.dirty[which].clear()

    def apply(self, edits, requests):
        data, dirty = self.data, self.dirty
        for i, value in edits.items():
            if data[i] == value:
                continue
            data[i] = value
            if i < _PALETTES:
                p = i % 256
                tile = 8 * (p // 32) + (p % 16) // 2
                if i < _OVERLAY:
                    dirty[0].add(tile)
                    dirty[2].add(tile)
                dirty[1].add(tile)
                dirty[3].add(tile)
            elif i < _THEME:
                theme, ink = divmod(i - _PALETTES, 16)
                bit = 1 << ink
                for which in (2 * theme, 2 * theme + 1):
                    self.planes[which][ink] = value
                    dirty[which].update(k for k, used in enumerate(self.inks[which]) if used & bit)

        if not requests:
            return ()
        which = 2 * data[_THEME] + data[_SHOW]
        if dirty[which]:
            self._repair(which)
        plane = self.planes[which]
        mapping = self.maps[4 * data[_MIRROR] + data[_TURN]]
        if len(requests) == 1:
            return (plane[mapping[requests[0]]],)
        positions = itemgetter(*requests)(mapping)
        return itemgetter(*positions)(plane)


def special(initial, count, compute):
    """Direct evaluator for the fixed icon schema. No callback dependency."""
    return _Canvas(initial)


def _badge():
    # A rounded landscape badge. The sun, cloud and trail live on a decal.
    base, decal = [], []
    for y in range(16):
        for x in range(16):
            edge = min(x, 15 - x) + min(y, 15 - y)
            if edge < 3:
                ink = None
            elif edge == 3 or x in (0, 15) or y in (0, 15):
                ink = 1
            elif y >= 8 + abs(x - 10) // 3:
                ink = 8 + (y > 12)
            elif y >= 5 + abs(x - 5):
                ink = 6 + (x > 5)
            else:
                ink = 2 + min(3, (x + 2 * y) // 7)
            base.append(ink)
            mark = None
            if (x - 11) ** 2 + (y - 4) ** 2 <= 5:
                mark = 10 if x < 12 else 11
            elif y == 3 and 2 <= x <= 6:
                mark = 12
            elif 9 <= y <= 14 and x == (9, 8, 7, 8, 9, 10)[y - 9]:
                mark = 13
            decal.append(mark)
    day = (0xf7f8ff, 0x112639, 0x2177aa, 0x319ec5, 0x68cfe3, 0xb3e4ec, 0x575876, 0x393f66,
           0x30826b, 0x14523f, 0xffd65a, 0xf8a449, 0xffffff, 0xf7dcab, 0xf87858, 0xc7423d)
    night = (0x1c2030, 0, 0x191834, 0x2d2755, 0x423b79, 0x83608f, 0x313a66, 0x1e2747,
             0x1d4a4b, 0x0a303b, 0xf1f0da, 0xa9c1de, 0x8b95cb, 0xa98f99, 0xe67366, 0xfecf86)
    return tuple(base + decal) + day + night + (0, 1, 0, 0)


def _page(x, y, source):
    # Interleave the thumbnail and an 8x8 magnifier. Four inspector samples
    # include a repeated pixel from the magnifier at the cursor.
    left, top = min(8, max(0, x - 4)), min(8, max(0, y - 4))
    requests = []
    for i in range(64):
        p = (top + i // 8) * 16 + left + i % 8
        requests.extend((_THUMB + i, _DISPLAY + p))
    cursor = 16 * y + x
    requests.extend((_SOURCE + source, _DISPLAY + cursor, 14, _THUMB + y // 2 * 8 + x // 2))
    return tuple(requests)


def cases(seed: int) -> dict[str, tuple]:
    random = Random(seed).random

    def draw(n):
        return int(random() * (1 << 53)) * n >> 53

    initial = _badge()
    state = list(initial)
    frames = [({}, _page(8, 8, 136))]

    def emit(changes, page):
        inverse = {i: state[i] for i in changes}
        for i, value in changes.items():
            state[i] = value
        frames.append((changes.copy(), page))
        return inverse

    for session in range(8):
        x, y = 2 + draw(12), 2 + draw(12)
        p = 16 * y + x
        # Center the display on the brush, then pin it during undo and redo.
        if state[_MIRROR]:
            x = 15 - x
        for _ in range(state[_TURN]):
            x, y = 15 - y, x
        page = _page(x, y, p)
        emit({p: 6 + draw(4), p + 1: 6 + draw(4)}, () if session % 3 == 1 else page)
        emit({_OVERLAY + p: 14, _OVERLAY + p + 16: 15}, page)
        color = _PALETTES + 16 * (session % 2) + 14
        emit({color: 0x800000 + draw(0x800000)}, page)
        controls = [{_TURN: (state[_TURN] + 1) % 4}, {_MIRROR: 1 - state[_MIRROR]},
                    {_THEME: 1 - state[_THEME]}, {_SHOW: 1 - state[_SHOW]}]
        undo = [emit(change, page) for change in controls]
        for inverse in reversed(undo):
            emit(inverse, page)
        for change in controls[:2]:
            emit(change, page)
        emit({}, page)
    return {"icon-preview-edits": (initial, _COUNT, _compute, frames)}
