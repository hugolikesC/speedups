"""Check whether source artwork can fill each output rectangle without upscaling."""

from bisect import bisect_right
from random import Random


def label():
    return ("Preflight a folder of images for responsive web layouts",
            "Check a few photos against custom frames in a collage proof")


def _job(frames, photos):
    # Identical dimensions on the same axis name the same requirement.
    ids = {}
    rules = []
    for width, height in frames:
        x = ids.setdefault((0, width), len(ids))
        y = ids.setdefault((1, height), len(ids))
        rules.append((x, y))
    return "kits", tuple(ids), tuple(rules), photos


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    def photo():
        # Mixed landscape, square and portrait sources with small edge trims.
        sizes = (480, 640, 800, 960, 1024, 1200, 1280, 1600, 1920, 2048, 2560)
        shapes = ((4, 3), (3, 2), (16, 9), (1, 1), (2, 3), (3, 4))
        width = sizes[pick(len(sizes))]
        a, b = shapes[pick(len(shapes))]
        return width - pick(24), (width * b + a // 2) // a - pick(24)

    # Four component shapes at six container widths and two pixel densities.
    inset = 8 + 4 * pick(4)
    exports = []
    for a, b in ((1, 1), (4, 3), (16, 9), (3, 4)):
        for container in (240, 320, 384, 480, 640, 960):
            width = container - 2 * inset
            height = (width * b + a // 2) // a
            for scale in (1, 2):
                exports.append((scale * width, scale * height))
    ordinary = _job(exports, tuple(photo() for _ in range(64)))

    # A single proof has independent frame dimensions and few source candidates.
    frames = tuple((300 + pick(1501), 240 + pick(1201)) for _ in range(18 + pick(7)))
    adverse = _job(frames, tuple(photo() for _ in range(4 + pick(4))))
    return {"ordinary": ordinary, "adverse": adverse}


def _axis(bounds, axis):
    # A larger source passes every threshold that a smaller source passes.
    groups = {}
    for j, size in enumerate(bounds):
        value = size[axis]
        groups[value] = groups.get(value, 0) | (1 << (8 * j))
    thresholds = sorted(groups)
    prefix = [0]
    for value in thresholds:
        prefix.append(prefix[-1] | groups[value])
    return thresholds, prefix


def special(payload):
    """Two dimensions per source, in width and height order."""
    kind, checks, rules, records = payload
    if kind != "kits":
        raise ValueError(kind)
    if not records:
        return ()
    bounds = []
    for rule in rules:
        limits = [0, 0]
        for index in rule:
            axis, size = checks[index]
            if size > limits[axis]:
                limits[axis] = size
        bounds.append((limits[0], limits[1]))

    # Small proofs need little work per frame. Avoid building two indexes.
    if len(records) < 8:
        return tuple(bytes(w >= x and h >= y for x, y in bounds)
                     for w, h in records)

    widths, wide = _axis(bounds, 0)
    heights, tall = _axis(bounds, 1)
    n = len(bounds)
    answers = []
    for w, h in records:
        match = wide[bisect_right(widths, w)] & tall[bisect_right(heights, h)]
        answers.append(match.to_bytes(n, "little"))
    return tuple(answers)
