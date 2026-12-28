"""Check a fixed alignment mark while reshaping triangulated vector artwork."""

from random import Random


def label():
    return ("Adjust the width of a ribbon over an alignment mark",
            "Drag the shared tip of a curved pointer across the mark")


def _drag(edits, index, start, end, samples):
    x, y = start
    dx, dy = end[0] - x, end[1] - y
    for t in range(1, samples + 1):
        edits.append((index, (x + dx * t // samples, y + dy * t // samples)))


def _ribbon(pick):
    points, faces, edits = [], [], []
    for i in range(9):
        x = 20 * (i - 4) + 6 + pick(8)
        points.extend(((x, -4 - pick(8)), (x, 16 + pick(8))))
        if i:
            a = 2 * i - 2
            faces.extend(((a, a + 2, a + 1), (a + 1, a + 2, a + 3)))

    # Narrow the strip one handle at a time, then widen it on the return pass.
    current = points.copy()
    for direction, indices in ((1, range(0, 18, 2)), (-1, range(16, -1, -2))):
        for i in indices:
            end = (current[i][0], direction * (3 + pick(8)))
            _drag(edits, i, current[i], end, 3 + pick(2))
            current[i] = end
    return "coverage", tuple(points), tuple(faces), tuple(edits)


def _pointer(pick):
    # A curved back edge and a common movable tip form a triangle fan.
    tip = (-21 - pick(6), pick(9) - 4)
    radius = 54 + pick(7)
    arc = tuple((radius - j * j // 4, 7 * j + pick(3) - 1)
                for j in range(-6, 7))
    faces = tuple((0, i, i + 1) for i in range(1, len(arc)))
    edits = []
    start = tip
    for sign in (1, -1, 1, -1):
        end = (sign * (16 + pick(9)), pick(13) - 6)
        _drag(edits, 0, start, end, 12 + pick(4))
        start = end
    return "coverage", (tip,) + arc, faces, tuple(edits)


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    return {"ordinary": _ribbon(pick), "adverse": _pointer(pick)}


def _crosses(a, b):
    x, y = a
    u, v = b
    if y > 0:
        return v <= 0 and u * y > x * v
    return v > 0 and x * v > u * y


def special(payload):
    """Maintain crossing parity per face, updating only incident edges."""
    kind, initial, faces, edits = payload
    if kind != "coverage":
        raise ValueError(kind)
    points = list(initial)
    links = [{} for _ in points]
    inside = 0
    for number, face in enumerate(faces):
        flag = 1 << number
        a = face[-1]
        for b in face:
            if a != b:
                edge = links[a].get(b)
                if edge is None:
                    # Both endpoints refer to the same mask and crossing bit.
                    edge = [0, _crosses(points[a], points[b])]
                    links[a][b] = links[b][a] = edge
                edge[0] ^= flag
                if edge[1]:
                    inside ^= flag
            a = b

    answers = []
    for i, position in edits:
        if points[i] != position:
            points[i] = position
            for neighbor, edge in links[i].items():
                crosses = _crosses(position, points[neighbor])
                if crosses != edge[1]:
                    inside ^= edge[0]
                    edge[1] = crosses
        answers.append(bool(inside))
    return tuple(answers)
