"""Four independently generated workloads for offline media production."""

from random import Random


def _cue_ms(stamp):
    hours, minutes = int(stamp[:2]), int(stamp[3:5])
    return ((hours * 60 + minutes) * 60 + int(stamp[6:8])) * 1000 + int(stamp[9:])


def _cues(seed):
    draw = Random(seed).random
    frame = 0
    rows = []
    for _ in range(4096):
        frame += 15 + int(draw() * 86)
        seconds, ms = divmod(40 * frame, 1000)  # 25 frames per second
        minutes, s = divmod(seconds, 60)
        h, m = divmod(minutes, 60)
        rows.append(f"{h:02d}:{m:02d}:{s:02d},{ms:03d}")
    return rows


def _dimensions(image):
    # The exporter writes a fixed P5 header layout without comments.
    width, height = image[3:image.index(b"\n", 3)].split()
    return int(width), int(height)


def _thumbnails(seed):
    draw = Random(seed).random
    sizes = ((96, 64), (128, 72), (120, 90))

    def frame(number):
        # Exposure steps above a gray ramp with a moving white marker.
        w, h = sizes[int(draw() * len(sizes))]
        header = f"P5\n{w} {h}\n255\n".encode("ascii")
        steps = b"".join(bytes([level]) * (w // 8) for level in range(0, 256, 36))
        ramp = bytes(range(64, 64 + w))
        y, x = divmod(number, w - 3)
        mark = ramp[:x] + b"\xff" * 4 + ramp[x + 4:]
        pixels = steps * (h // 2) + ramp * y + mark * 4 + ramp * (h // 2 - y - 4)
        return header, pixels

    slates = [frame(i) for i in range(32)]
    items = []
    for i in range(1280):
        if draw() < 0.68:
            header, pixels = slates[int(draw() * len(slates))]
        else:
            header, pixels = frame(32 + i)
        items.append(header + pixels)  # A fresh byte buffer for every clip.
    return items


def _text_width(row):
    return row[3], row[4]


def _layout(row):
    """Fewest lines, then least squared slack, then earliest word break."""
    _, _, _, text, width = row
    n = len(text)
    if n <= width:
        return (text,)
    if n > 2 * width + 1:
        return None
    # With one break, total slack is fixed. Look on either side of center.
    mid = (n + 1) // 2
    i = text.rfind(" ", 0, mid)
    j = text.find(" ", mid)
    if i < 0 or (j >= 0 and i + j < n - 1):
        i = j
    if i < 0 or i > width or n - 1 - i > width:
        return None
    return text[:i], text[i + 1:]


def _captions(seed):
    draw = Random(seed).random

    def choose(values):
        return values[int(draw() * len(values))]

    leads = ("At dawn, the", "Here the", "Now the", "At low tide, the",
             "In the distance, the", "Nearby, the", "Across the bay, the")
    birds = ("egret", "crane", "heron", "tern", "gull", "curlew", "plover", "sandpiper")
    moves = ("moves", "turns", "heads", "makes its way", "flies", "glides")
    places = ("toward the reeds.", "toward the open sea.", "toward the pier.",
              "toward the marsh.", "toward the far bank.", "toward the mudflats.")
    cues = []
    start = 0
    for _ in range(1536):
        words = tuple(map(choose, (leads, birds, moves, places)))
        if draw() < 0.10:
            words = choose((("[Water", "lapping]"), ("[Birds", "calling]"),
                            ("[Wind in", "the reeds]")))
        end = start + 60 + int(51 * draw())
        cues.append((start, end, words))
        start = end + 3 + int(15 * draw())
    # Wide and narrow masters followed by review copies. Rebuild the text.
    return [[track, start, end, " ".join(words), width]
            for track, width in enumerate((42, 32, 42, 32))
            for start, end, words in cues]


_INKS = (
    (20, 24, 28), (240, 240, 244), (104, 112, 128), (196, 202, 212),
    (213, 65, 52), (245, 175, 40), (235, 220, 75), (42, 135, 70),
    (56, 188, 181), (57, 103, 187), (108, 63, 145), (223, 112, 174),
)


def _nearest_ink(rgb):
    r, g, b = rgb
    best = 3 * 255 * 255 + 1
    for i, (red, green, blue) in enumerate(_INKS):
        dr, dg, db = r - red, g - green, b - blue
        distance = dr * dr + dg * dg + db * db
        if distance < best:
            best, choice = distance, i
    return choice


def _pixels(seed):
    # A 48 by 24 preview with color bars and a gradient swatch.
    draw = Random(seed).random
    paints = [tuple(int(draw() * 256) for _ in range(3)) for _ in range(8)]
    rows = []
    for y in range(24):
        for x in range(48):
            if 4 <= x < 44 and 4 <= y < 14:
                r, g, b = (x - 4) * 255 // 39, (y - 4) * 255 // 9, paints[0][2]
            else:
                r, g, b = paints[x // 6] if y >= 18 else paints[0]
            rows.append((r, g, b))
    return rows


def cases(seed):
    """Return (name, operation, fresh list factory, optional key) entries."""
    return [
        ("n-cues", _cue_ms, lambda: _cues(seed), None),
        ("n-thumbnails", _dimensions, lambda: _thumbnails(seed), None),
        ("n-captions", _layout, lambda: _captions(seed), _text_width),
        ("n-palette", _nearest_ink, lambda: _pixels(seed), None),
    ]
