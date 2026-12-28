"""Choose the darkest tile positions in an isometric pixel-art editor."""

from random import Random


_MATERIALS = ("stone", "paver", "wood", "slate", "brick", "stucco", "sand", "gravel",
              "glass", "copper", "steel", "plaster", "tile", "marble", "trim", "rubber")
_INKS = ("ink0", "ink1", "ink2", "ink3", "ink4", "ink5", "ink6", "ink7",
         "ink8", "ink9", "ink10", "ink11", "ink12", "ink13", "ink14", "ink15",
         "ink16", "ink17", "ink18", "ink19", "ink20", "ink21", "ink22", "ink23",
         "ink24", "ink25", "ink26", "ink27", "ink28", "ink29", "ink30", "ink31")
_LIGHTS = (("day_top", "day_n", "day_e", "day_s", "day_w"),
           ("sunset_top", "sunset_n", "sunset_e", "sunset_s", "sunset_w"),
           ("dusk_top", "dusk_n", "dusk_e", "dusk_s", "dusk_w"))


def label():
    return "Darkest visible faces in an isometric tile editor"


def k():
    return 8


def score(item, read):
    ink = read(_MATERIALS[item & 15])
    base = read(_INKS[ink])
    lighting = _LIGHTS[read("lighting")]
    shade = read(lighting[0])
    walls = item >> 4
    if walls:
        left = read("camera")
        right = (left + 1) & 3
        if walls & (1 << left):
            shade = min(shade, read(lighting[1 + left]))
        if walls & (1 << right):
            shade = min(shade, read(lighting[1 + right]))
    return base + shade


def post(value):
    # Clip the editor's brightness to one byte, then render in sixteen shades.
    return 15 - (min(255, max(0, value)) >> 4)


def _settings(draw):
    state = {"camera": draw(4), "lighting": draw(3)}
    for name in _MATERIALS:
        state[name] = draw(32)
    for name in _INKS:
        state[name] = 56 + draw(177)
    offsets = ((24, -24, -12, -40, 8), (4, -52, -36, 12, -20),
               (-16, -48, -28, -60, -36))
    for fields, defaults in zip(_LIGHTS, offsets):
        for field, offset in zip(fields, defaults):
            state[field] = offset + draw(17) - 8
    return state


def _terrain(draw, width, height, rough):
    # A one-cell border supplies neighbours for the edge codes.
    step = 1 if rough else 4
    grid = []
    for y in range(height + 2):
        if y % step == 0:
            strip = [(draw(6), draw(16 if rough else 8))
                     for _ in range(0, width + 2, step)]
        line = []
        for x in range(width + 2):
            z, material = strip[x // step]
            if not rough and draw(10) == 0:
                z += 1
                material = 8 + draw(8)
            line.append((z, material))
        grid.append(line)
    tiles = []
    for y in range(1, height + 1):
        line = []
        for x in range(1, width + 1):
            z, material = grid[y][x]
            code = material
            if z > grid[y - 1][x][0]:
                code |= 16
            if z > grid[y][x + 1][0]:
                code |= 32
            if z > grid[y + 1][x][0]:
                code |= 64
            if z > grid[y][x - 1][0]:
                code |= 128
            line.append(code)
        tiles.append(line)
    return tiles


def _editing(draw):
    scene = _terrain(draw, 24, 18, False)
    state = _settings(draw)
    initial = tuple(state.items())
    frames = []
    for x, y in ((0, 0), (3, 1), (6, 3), (8, 6)):
        view = tuple(item for line in scene[y:y + 12] for item in line[x:x + 16])
        material = _MATERIALS[view[draw(len(view))] & 15]
        old = state[material]
        new = (old + 1 + draw(31)) % 32
        camera = (state["camera"] + 1 + draw(3)) % 4
        light = (state["lighting"] + 1 + draw(2)) % 3
        face = _LIGHTS[light][1 + camera]
        offset = draw(97) - 72
        # Pan, try a colour, relink the selected material and refine its light.
        for changes in ((), ((_INKS[old], 56 + draw(177)),), ((material, new),),
                        ((_INKS[new], 56 + draw(177)),), (("camera", camera),),
                        (("lighting", light),), ((face, offset),), ((face, offset + 3),)):
            state.update(changes)
            frames.append((changes, view))
    return initial, tuple(frames)


def _imports(draw):
    state = _settings(draw)
    initial = tuple(state.items())
    frames = []
    for _ in range(30):
        # Each imported terrain patch brings its own palette and lighting.
        style = _settings(draw)
        changes = tuple((name, v) for name, v in style.items() if state[name] != v)
        state = style
        scene = _terrain(draw, 14 + draw(5), 11 + draw(4), True)
        frames.append((changes, tuple(item for line in scene for item in line)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    return {"ordinary": _editing(draw), "adverse": _imports(draw)}


def _lookup(state, ramp):
    # Each block maps all 16 materials for one combination of visible walls.
    palette = bytes(state[_INKS[state[m]]] for m in _MATERIALS)
    fields = _LIGHTS[state["lighting"]]
    camera = state["camera"]
    top = state[fields[0]]
    left = min(top, state[fields[1 + camera]])
    right = min(top, state[fields[1 + ((camera + 1) & 3)]])
    flat = palette.translate(ramp[128 + top:384 + top])
    first = flat if left == top else palette.translate(ramp[128 + left:384 + left])
    second = flat if right == top else palette.translate(ramp[128 + right:384 + right])
    both = first if left <= right else second
    if camera == 3:
        # The two visible wall flags straddle the ends of the four-bit mask.
        return (flat + second) * 4 + (first + both) * 4
    copies = 1 << camera
    return (flat * copies + first * copies + second * copies + both * copies) * (4 >> camera)


def _winners(shades, limit):
    selected = []
    for grade in range(15, -1, -1):
        i = shades.find(grade)
        while i >= 0:
            selected.append(i)
            if len(selected) == limit:
                return tuple(selected)
            i = shades.find(grade, i + 1)
    return tuple(selected)


def special(payload):
    initial, frames = payload
    state = dict(initial)
    # All possible unclipped brightnesses, from -128 through 382.
    ramp = bytes([15]) * 128 + b"".join(bytes([i]) * 16 for i in range(15, -1, -1)) + bytes(127)
    lookup = previous = b""
    answer = ()
    replies = []
    limit = k()
    for changes, items in frames:
        if changes or not lookup:
            state.update(changes)
            lookup = _lookup(state, ramp)
        shades = bytes(items).translate(lookup)
        if shades != previous:
            answer = _winners(shades, limit)
            previous = shades
        replies.append(answer)
    return tuple(replies)
