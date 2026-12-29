"""Count thumbnail slots in the image section of each catalogue page."""


def label():
    return "Catalogue page thumbnail capacity"


def _axis(index, base_span, base_tile):
    # A template combines one span, one thumbnail dimension and one gutter.
    span = base_span + 12 * (index // 16)
    tile = base_tile + 18 * (index // 4 % 4)
    gap = 6 * (index % 4)
    return f"{span:03d} {tile:03d} {gap:03d}"


def make(seed, n, k):
    job = (seed * 104729) % 10_000_000_000
    pages = []
    for i in range(n):
        # An odd stride visits every pair in the 256 by 256 template grid.
        pair = (7919 * seed + 2537 * (i % k)) % 65536
        horizontal, vertical = divmod(pair, 256)
        x = _axis(horizontal, 360, 54)
        y = _axis(vertical, 504, 72)
        pages.append(f"{job:010d}-{i + 1:04d} {x} {y}")
    return tuple(pages)


def prepare(item):
    # Skip the ten-digit job, hyphen, four-digit page number and space.
    return item[16:]


def finish(value):
    width, tile_w, gap_x, height, tile_h, gap_y = map(int, value.split())
    across = (width + gap_x) // (tile_w + gap_x)
    down = (height + gap_y) // (tile_h + gap_y)
    return across * down


def _fit(axis):
    span, tile, gap = map(int, axis.split())
    return (span + gap) // (tile + gap)


def fast(items):
    layouts = {}
    counts = {}
    answers = []
    for item in items:
        layout = item[16:]
        capacity = layouts.get(layout)
        if capacity is None:
            # Different layouts can agree on either dimension. Both use
            # the same rule, so a dimension can even move between axes.
            x = layout[:11]
            across = counts.get(x)
            if across is None:
                across = counts[x] = _fit(x)
            y = layout[12:]
            down = counts.get(y)
            if down is None:
                down = counts[y] = _fit(y)
            capacity = layouts[layout] = across * down
        answers.append(capacity)
    return tuple(answers)
