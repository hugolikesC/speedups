"""Preview exposed vertical faces in an isometric tile editor."""

from random import Random


def label():
    return "Isometric tile editor cutaway faces"


def _height(tile, read):
    top = read(f"top_{tile}")
    if top and top <= read("cut"):
        return top
    return read(f"base_{tile}")


def score(item, read):
    tile, side = divmod(item, 2)
    level = _height(tile, read)
    if level == 0:
        return 0
    direction = (read("turn") + side) % 4
    cols = read("cols")
    if direction == 0:  # east
        if tile % cols == cols - 1:
            return level
        other = tile + 1
    elif direction == 1:  # south
        other = tile + cols
        if other >= cols * read("rows"):
            return level
    elif direction == 2:  # west
        if tile % cols == 0:
            return level
        other = tile - 1
    else:  # north
        if tile < cols:
            return level
        other = tile - cols
    return level - _height(other, read)


def post(value):
    """Clip occluded faces and cover any partial final pixel."""
    return (value + 3) // 4 if value > 0 else 0


def _scene(draw, orbit):
    cols, rows = (10, 6) if orbit else (8, 6)
    n = cols * rows
    turn = draw(4)
    initial = [("cols", cols), ("rows", rows), ("turn", turn), ("cut", 95)]
    for i in range(n):
        initial.append((f"base_{i}", draw(32)))
        raised = draw(4) < (3 if orbit else 1)
        initial.append((f"top_{i}", 32 + draw(96) if raised else 0))

    frames = []
    for frame in range(36 if orbit else 40):
        changes = []
        x0, y0 = draw(cols), draw(rows)
        wide, tall = (3, 2) if orbit else (1 + draw(3), 1)
        brush = tuple(y * cols + x for y in range(y0, min(rows, y0 + tall))
                      for x in range(x0, min(cols, x0 + wide)))
        if frame and orbit:
            turn = (turn + 1) % 4
            changes.append(("turn", turn))
            changes.append(("cut", (47, 71, 95, 127, 103, 79)[frame % 6]))
            if frame % 4 == 0:
                for i in brush:
                    changes.extend(((f"base_{i}", draw(32)), (f"top_{i}", 32 + draw(96))))
        elif frame:
            if frame % 10 == 4:
                turn = (turn + 1) % 4
                changes.append(("turn", turn))
            elif frame % 10 == 7:
                changes.append(("cut", 31 + draw(97)))
            elif frame % 10 != 9:  # Cursor motion alone also requests a preview.
                tool = draw(4)
                for i in brush:
                    if tool < 2:
                        changes.append((f"base_{i}", draw(32)))
                    else:
                        changes.append((f"top_{i}", 32 + draw(96) if tool == 2 else 0))

        def depth(tile):
            y, x = divmod(tile, cols)
            return (x + y, y - x, -x - y, x - y)[turn]

        # Back-to-front draw commands, then another pass for the brush outline.
        order = sorted(range(n), key=depth)
        order.extend(brush)
        items = tuple(2 * i + side for i in order for side in (0, 1))
        frames.append((tuple(changes), items))
    return tuple(initial), tuple(frames)


def cases(seed):
    unit = Random(seed).random

    def draw(n):
        return int(unit() * n)

    return {"ordinary": _scene(draw, False), "adverse": _scene(draw, True)}


class _View:
    """A camera direction fixes the two neighboring cells for each tile."""

    __slots__ = ("edges", "incident", "dirty", "values", "items", "answer")

    def __init__(self, cols, rows, turn):
        n = cols * rows
        self.edges = []
        self.incident = [[] for _ in range(n)]
        for i in range(n):
            y, x = divmod(i, cols)
            neighbors = (i + 1 if x + 1 < cols else n,
                         i + cols if y + 1 < rows else n,
                         i - 1 if x else n, i - cols if y else n)
            for direction in (turn, (turn + 1) % 4):
                j = neighbors[direction]
                slot = len(self.edges)
                self.edges.append((i, j))
                self.incident[i].append(slot)
                if j != n:
                    self.incident[j].append(slot)
        self.dirty = set()
        self.values = None

    def draw(self, levels, pixels, items):
        if self.values is None or len(self.dirty) * 4 >= len(self.edges):
            values = [pixels[levels[i] - levels[j]] for i, j in self.edges]
            self.values = values
        else:
            if not self.dirty and self.items == items:
                return self.answer
            values = self.values
            for tile in self.dirty:
                for slot in self.incident[tile]:
                    i, j = self.edges[slot]
                    values[slot] = pixels[levels[i] - levels[j]]
        self.dirty.clear()
        self.items = items
        self.answer = tuple(map(values.__getitem__, items))
        return self.answer


def special(payload):
    initial, frames = payload
    state = dict(initial)
    n = state["cols"] * state["rows"]
    fields = [(f"top_{i}", f"base_{i}") for i in range(n)]
    owner = {key: i for i, pair in enumerate(fields) for key in pair}
    # Nonnegative differences index the front. Negative differences
    # index the trailing zeros using Python's negative indexing.
    pixels = tuple(map(post, range(128))) + (0,) * 127
    levels = [0] * (n + 1)  # the final cell is the exterior
    views = {}
    answers = []
    last_cut = shape = None
    for changes, items in frames:
        state.update(changes)
        cut = state["cut"]
        if cut != last_cut:
            candidates = range(n)
        else:
            candidates = (owner[key] for key, _ in changes if key in owner)
        last_cut = cut
        changed = []
        for tile in candidates:
            cover, ground = fields[tile]
            top = state[cover]
            level = top if 0 < top <= cut else state[ground]
            if level != levels[tile]:
                levels[tile] = level
                changed.append(tile)

        size = state["cols"], state["rows"]
        if size != shape:
            views.clear()
            shape = size
        elif changed:
            for view in views.values():
                view.dirty.update(changed)

        turn = state["turn"]
        if turn not in views:
            views[turn] = _View(*size, turn)
        answers.append(views[turn].draw(levels, pixels, items))
    return tuple(answers)
