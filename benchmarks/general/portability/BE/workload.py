"""Plan catalog renditions from immutable photo metadata snapshots."""

from random import Random


def compute(row):
    revision = row[10]
    if revision == row[11]:
        return (0, 0, 0, 0)

    attention = row[2]
    mark = row[4]
    if not attention and mark < 0:
        return (0, 0, 0, 0)
    priority = 1 + 12 * attention + 6 * (mark == 1) + row[3]

    mode = row[1]
    w, h = row[5], row[6]
    swap = mode != 0 and row[7] >= 5
    if mode == 0:
        w = h = min(256, w, h)
    else:
        if swap:
            w, h = h, w
        if mode == 1 and (w > 1920 or h > 1080):
            if w * 1080 >= h * 1920:
                w, h = 1920, max(1, h * 1920 // w)
            else:
                w, h = max(1, w * 1080 // h), 1080

    # Embedded previews are in sensor coordinates and precede any edits.
    if mode != 2 and revision == 0:
        need_w, need_h = (h, w) if swap else (w, h)
        if row[8] >= need_w and row[9] >= need_h:
            return (1, priority, w, h)
    return (2 if row[12] else 3, priority, w, h)


def special(rows, requests):
    return tuple(map(compute, rows))


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    def pick(values):
        return values[draw(len(values))]

    def photo(w, h):
        stars = pick((0, 0, 0, 0, 1, 2, 3, 4, 5))
        mark = pick((-1, 0, 0, 0, 0, 0, 0, 1, 1))
        orientation = pick((1, 1, 1, 1, 3, 6, 8))
        scale = pick((0, 2, 4, 4, 8))
        pw, ph = (w // scale, h // scale) if scale else (0, 0)
        revision = pick((0, 0, 0, 0, 1, 2, 3))
        return stars, mark, w, h, orientation, pw, ph, revision

    formats = ((6000, 4000), (4032, 3024), (8192, 5464), (5472, 3648))
    ordinary = []
    exports = []
    for page in range(8 + draw(2)):
        # A contact sheet shows 24 images, including eight prefetched tiles.
        camera = pick(formats)
        ahead, visible, inspect = [], [], []
        for j in range(24):
            key = page * 24 + j
            meta = photo(*camera)
            stars, mark = meta[:2]
            local = int(draw(5) != 0)
            tile_version = pick((-1, -1, 0, meta[-1]))
            tile = meta + (tile_version, local)
            if j < 8:
                ahead.append((key, 0, 0) + tile)
            visible.append((key, 0, 1) + tile)
            if mark == 1 or stars >= 4 or draw(8) == 0:
                inspect.append((key, 1, 2) + meta + (pick((-1, -1, 0)), local))
            if mark == 1 and stars >= 3:
                exports.append((key, 2, 2) + meta + (-1, local))
        ordinary.extend(ahead)
        ordinary.extend(visible)
        ordinary.extend(inspect)
    ordinary.extend(exports)

    # After migration, a merged backlog has no rendered versions on disk.
    adverse = []
    for key in range(320 + draw(129)):
        meta = photo(640 + draw(7600), 480 + draw(5600))
        mode = pick((0, 1, 1, 2))
        attention = draw(3)
        local = draw(2)
        adverse.append((key, mode, attention) + meta + (-1, local))
    return {'ordinary': (tuple(ordinary), ()), 'adverse': (tuple(adverse), ())}
