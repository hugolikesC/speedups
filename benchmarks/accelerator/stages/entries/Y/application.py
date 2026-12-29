"""Display nominal rectangular hollow sections on a workshop cut list."""


def label():
    return "Cut list labels for rectangular hollow sections"


def make(seed, n, k):
    serial_base, start = divmod(seed - 1, 32768)
    stride = 2 * ((997 * seed) % 16384) + 1
    pieces = []
    for i in range(n):
        # An odd stride visits all 64 by 64 by 8 profiles before repeating.
        slot = (start + (i % k) * stride) % 32768
        width = 20 + 5 * (slot % 64)
        height = 20 + 5 * ((slot // 64) % 64)
        half_steps = 1 + slot // 4096
        section = (width * 1000 + height) * 10 + half_steps
        pieces.append(section * 100000 + serial_base + i + 1)
    return tuple(pieces)


def prepare(item):
    """The catalogue uses seven ASCII digits, including any leading zeroes."""
    return b"%07d" % (item // 100000)


def finish(value):
    """Format the outside dimensions, wall, clear opening and material area."""
    width = int(value[:3])
    height = int(value[3:6])
    half_steps = int(value[6:])
    # Two opposing walls together remove half_steps whole millimetres.
    inner_w = width - half_steps
    inner_h = height - half_steps
    area = width * height - inner_w * inner_h
    return (f"{width} x {height} mm, wall {half_steps / 2:.1f} mm, "
            f"opening {inner_w} x {inner_h} mm, area {area} mm2")


def fast(items):
    labels = {}
    walls = {}
    result = []
    for item in items:
        section = item // 100000
        text = labels.get(section)
        if text is None:
            sides, loss = divmod(section, 10)
            width, height = divmod(sides, 1000)
            wall = walls.get(loss)
            if wall is None:
                wall = walls[loss] = f"{loss / 2:.1f}"
            area = loss * (width + height - loss)
            text = (f"{width} x {height} mm, wall {wall} mm, "
                    f"opening {width - loss} x {height - loss} mm, area {area} mm2")
            labels[section] = text
        result.append(text)
    return tuple(result)
