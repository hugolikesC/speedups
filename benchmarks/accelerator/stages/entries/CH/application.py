"""Fit video previews into square contact sheet tiles using display metadata."""

_SIDE = 256
_PIXEL_RATIOS = ("8:9", "16:15", "4:3", "32:27")


def label():
    return "Center rotated video previews in square tiles"


def make(seed, n, k):
    if not n:
        return ()
    profiles = []
    for j in range(k):
        # Visit a grid of frame widths and crop heights without replacement.
        code = (4051 * seed + 7919 * j) % 16384
        column, crop = divmod(code, 128)
        width = 640 + 16 * column
        height = 2 * (9 * width // 32 + crop - 64)
        if (column + crop + seed) % 5 == 0:
            width, height = height, width
        rotation = 90 * ((column + 3 * crop + seed) % 4)
        index = (column + crop // 4 + seed // 16384) % 16
        aspect = _PIXEL_RATIOS[index] if index < len(_PIXEL_RATIOS) else "1:1"
        profiles.append(f"{rotation}|{width}x{height}@{aspect}")
    first = seed * 8192
    return tuple(f"V{first + i:013d}|{profiles[i % k]}" for i in range(n))


def prepare(item):
    return item.partition("|")[2]


def finish(value):
    angle, raster = value.split("|")
    size, aspect = raster.split("@")
    width, height = map(int, size.split("x"))
    across, down = map(int, aspect.split(":"))
    width *= across
    height *= down
    if angle in ("90", "270"):
        width, height = height, width

    if width >= height:
        height = max(1, (_SIDE * height + width // 2) // width)
        width = _SIDE
    else:
        width = max(1, (_SIDE * width + height // 2) // height)
        height = _SIDE
    left = (_SIDE - width) // 2
    top = (_SIDE - height) // 2
    return f"{width}x{height}+{left}+{top}"


def fast(items):
    rasters = {}
    ratios = {}
    layouts = [None] * (_SIDE + 1)
    answers = []
    for item in items:
        _, angle, raster = item.split("|")
        pair = rasters.get(raster)
        if pair is None:
            size, aspect = raster.split("@")
            w, h = size.split("x")
            width, height = int(w), int(h)
            if aspect != "1:1":
                ratio = ratios.get(aspect)
                if ratio is None:
                    a, b = aspect.split(":")
                    ratio = ratios[aspect] = (int(a), int(b))
                width *= ratio[0]
                height *= ratio[1]

            # Transposing swaps the result axes but preserves the shorter edge.
            tall = width < height
            if tall:
                width, height = height, width
            edge = (_SIDE * height + width // 2) // width or 1
            choices = layouts[edge]
            if choices is None:
                pad = (_SIDE - edge) // 2
                wide = f"{_SIDE}x{edge}+0+{pad}"
                high = f"{edge}x{_SIDE}+{pad}+0"
                choices = layouts[edge] = ((wide, high), (high, wide))
            pair = rasters[raster] = choices[tall]
        answers.append(pair[angle in ("90", "270")])
    return tuple(answers)
