"""Check whether horizontal plotter span boundaries fit signed 16-bit fields."""

from random import Random


def label():
    return ("Repositioning striped bands in a plotter stencil",
            "Touching up short scanlines along the right edge of a plot")


def special(payload):
    """Every nonempty scanline lists its horizontal boundaries in order."""
    kind, initial, edits = payload
    if kind != "audio":
        raise ValueError(kind)
    outside = {i for i, line in enumerate(initial)
               if line[0] < -32768 or line[-1] > 32767}
    answers = [not outside]
    for i, line in edits:
        if line[0] < -32768 or line[-1] > 32767:
            outside.add(i)
        elif outside:
            outside.discard(i)
        answers.append(not outside)
    return tuple(answers)


def _pattern(draw):
    # Allocate one filled span inside each stripe, leaving gaps between spans.
    count = 8 + draw(15)
    pitch = (36000 + draw(18001)) // count
    origin = -(count * pitch // 2)
    edges = []
    for j in range(count):
        x = origin + j * pitch
        edges.append(x + draw(pitch // 4))
        edges.append(x + pitch - 1 - draw(pitch // 4))
    return tuple(edges)


def _shift(line, amount):
    return tuple(x + amount for x in line)


def _bands(draw):
    # Each band can slide independently along the horizontal guide.
    bands = []
    initial = []
    offsets = []
    for _ in range(5):
        lines = tuple(_pattern(draw) for _ in range(4 + draw(4)))
        offset = draw(4001) - 2000
        bands.append((len(initial), lines))
        offsets.append(offset)
        initial.extend(_shift(line, offset) for line in lines)

    edits = []
    for _ in range(12):
        index = draw(len(bands))
        base, lines = bands[index]
        tentative = (1 if draw(2) else -1) * (2500 + draw(14501))
        guide = draw(6001) - 3000
        for destination in (tentative, guide):
            start = offsets[index]
            steps = 2 + draw(3)
            for step in range(1, steps + 1):
                delta = start + (destination - start) * step // steps
                for j, line in enumerate(lines):
                    edits.append((base + j, _shift(line, delta)))
            offsets[index] = destination
    return "audio", tuple(initial), tuple(edits)


def _touchups(draw):
    # A narrow solid strip near the right boundary, with a gently curved edge.
    initial = []
    for y in range(256):
        right = 32767 - 7 - (y - 128) ** 2 // 1300 - draw(4)
        initial.append((right - 180 - draw(41), right))
    edits = []
    for section in range(12):
        i = 8 + section * 20 + draw(20)
        left, right = initial[i]
        # Preview an extension, then settle the handle near its original edge.
        edits.append((i, (left, right + 5 + draw(16))))
        edits.append((i, (left, right + 1 + draw(5))))
    return "audio", tuple(initial), tuple(edits)


def cases(seed):
    random_value = Random(seed).random

    def draw(n):
        return int(random_value() * n)

    return {"ordinary": _bands(draw), "adverse": _touchups(draw)}
