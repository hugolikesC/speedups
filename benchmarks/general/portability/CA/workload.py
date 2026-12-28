"""Catalog timestamps and preview geometry for an import of photo metadata."""

from random import Random


EDGE = 512
NO_ZONE = 1440
DAY = 86400


def compute(row):
    """Return UTC day, second, time source, orientation and preview dimensions."""
    local = row[3]
    if local == -1:
        stamp, source = row[6], 2
    else:
        offset = row[4]
        source = 0
        if offset == NO_ZONE:
            offset = row[5]
            source = 1
        if offset == NO_ZONE:
            stamp, source = row[6], 2
        else:
            stamp = local - 60 * offset
    day, second = divmod(stamp, DAY)

    w, h = row[0], row[1]
    orientation = row[2] or 1
    if orientation >= 5:
        w, h = h, w
    if w >= h:
        if w > EDGE:
            h = max(1, (h * EDGE + w // 2) // w)
            w = EDGE
    elif h > EDGE:
        w = max(1, (w * EDGE + h // 2) // h)
        h = EDGE
    return day, second, source, orientation, w, h


def special(rows, requests):
    """Process native tuples in one pass. Scale before orienting."""
    answers = []
    append = answers.append
    for w, h, tag, local, embedded, device, modified in rows:
        if local < 0 or (embedded == NO_ZONE and device == NO_ZONE):
            stamp, source = modified, 2
        elif embedded == NO_ZONE:
            stamp, source = local - 60 * device, 1
        else:
            stamp, source = local - 60 * embedded, 0
        day, second = divmod(stamp, DAY)

        if w > EDGE and w >= h:
            h = (h * EDGE + w // 2) // w or 1
            w = EDGE
        elif h > EDGE:
            w = (w * EDGE + h // 2) // h or 1
            h = EDGE
        if tag >= 5:
            w, h = h, w
        append((day, second, source, tag or 1, w, h))
    return tuple(answers)


def cases(seed):
    draw = Random(seed).random

    def pick(stop):
        return int(draw() * stop)

    def choose(items):
        return items[pick(len(items))]

    # Each source contributes a batch in capture order. Some exported
    # copies have only file times, or wall times with no usable offset.
    sources = (
        (((4032, 3024), (3840, 2160)), (1, 1, 6, 8), 330, 330, True),
        (((6000, 4000), (3000, 2000)), (1, 1, 1, 6, 8), NO_ZONE, -420, True),
        (((480, 320), (320, 480), (1280, 720)), (0, 1), NO_ZONE, NO_ZONE, False),
        (((4608, 3456), (1920, 1080)), (1, 3, 6, 8), NO_ZONE, NO_ZONE, True),
    )
    ordinary = []
    for sizes, tags, embedded, device, has_clock in sources:
        stamp = DAY * (1000 + pick(600)) + pick(DAY)
        zone = embedded if embedded != NO_ZONE else device
        if zone == NO_ZONE:
            zone = 60
        for _ in range(64 + pick(65)):
            stamp += pick(46)
            w, h = choose(sizes)
            local = stamp + 60 * zone if has_clock else -1
            ordinary.append((w, h, choose(tags), local, embedded, device, stamp + pick(90)))

    # A mixed archive arrives without device grouping. Include small
    # previews, arbitrary crops and partially stripped clock metadata.
    offsets = (-480, -210, 0, 60, 330, 345, 600, NO_ZONE, NO_ZONE)
    adverse = []
    for _ in range(len(ordinary)):
        bound = 512 if pick(4) == 0 else 8000
        w, h = 1 + pick(bound), 1 + pick(bound)
        clock = DAY * (500 + pick(1500)) + pick(DAY)
        local = clock if pick(5) else -1
        adverse.append((w, h, pick(9), local, choose(offsets), choose(offsets),
                        clock + pick(90 * DAY)))
    return {'ordinary': (tuple(ordinary), ()), 'adverse': (tuple(adverse), ())}
