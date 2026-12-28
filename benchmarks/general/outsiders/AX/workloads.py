"""Render tile maps from a landscape editor's branching paint history."""

from random import Random


_WIDTH = 72
_HEIGHT = 40


def label():
    return ("Landscape plan checkpoints and comparisons after undo",
            "Gallery of independent planting bed placements on the same lawn")


def _paint(nodes, parent, x, y, width, height, tile):
    band = tile * width
    for row in range(y, y + height):
        nodes.append((parent, (row * _WIDTH + x, band)))
        parent = len(nodes)
    return parent


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    # A lawn with two intersecting paths, stored without line separators.
    west, north = 12 + pick(48), 8 + pick(24)
    strip = "g" * west + "pp" + "g" * (_WIDTH - west - 2)
    lawn = strip * north + "p" * (2 * _WIDTH) + strip * (_HEIGHT - north - 2)

    nodes = []
    history = [0]
    wanted = [0]
    for stage in range(12 + pick(4)):
        old = None
        if stage and pick(3) == 0:
            old = history[-1]
            del history[-(1 + pick(3)):]
        for brush in range(8):
            width, height = 1 + pick(14), 1 + pick(5)
            x, y = pick(_WIDTH - width + 1), pick(_HEIGHT - height + 1)
            tile = "fspg"[pick(4)]
            current = _paint(nodes, history[-1], x, y, width, height, tile)
            history.append(current)
            if brush == 0 and old is not None:
                wanted.extend((current, old))
            if brush in (3, 7):
                wanted.append(current)
    ordinary = ("draft", lawn, tuple(nodes), tuple(wanted))

    # Each gallery cell shows just one possible placement of the same bed.
    nodes, wanted = [], []
    width, height = 3 + pick(5), 3 + pick(3)
    for y in range(0, _HEIGHT, 5):
        for x in range(0, _WIDTH, 8):
            left = x + (8 - width) // 2
            top = y + (5 - height) // 2
            wanted.append(_paint(nodes, 0, left, top, width, height, "f"))
    adverse = ("draft", lawn, tuple(nodes), tuple(wanted))
    return {"ordinary": ordinary, "adverse": adverse}


def special(payload):
    """Materialize requested frames and forks, buffering intervening edits."""
    tag, root, nodes, wanted = payload
    if tag != "draft":
        raise ValueError(tag)
    if not wanted:
        return ()

    # The first encounter with an existing path identifies a join. Every
    # required node between two marked versions serves only one descendant.
    marked = set(wanted)
    seen = {0}
    for version in wanted:
        while version not in seen:
            seen.add(version)
            version = nodes[version - 1][0]
        marked.add(version)

    frames = {0: root}
    marked.discard(0)
    for version in sorted(marked):
        parent, edit = nodes[version - 1]
        if parent in frames:
            text = frames[parent]
            begin, patch = edit
            frames[version] = text[:begin] + patch + text[begin + len(patch):]
            continue
        trail = [edit]
        while parent not in frames:
            parent, edit = nodes[parent - 1]
            trail.append(edit)
        canvas = bytearray(frames[parent], "ascii")
        for begin, patch in reversed(trail):
            canvas[begin:begin + len(patch)] = patch.encode("ascii")
        frames[version] = canvas.decode("ascii")
    return tuple(map(frames.__getitem__, wanted))
