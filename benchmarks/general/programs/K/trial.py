"""Ordered batch reports from successive snapshots of fixed-width records."""
from functools import cache
from itertools import starmap
from random import Random
from struct import Struct


_BLOCK = 32


def label():
    return ("Update departure signs after timetable corrections",
            "Recalculate shipment weights as cartons enter or leave the manifest",
            "Refresh a signal envelope after edits and a change of zero point",
            "Reorder standard cartons behind a fixed dispatch list")


def _departure(offset):
    def text(route, minute, bay, delayed):
        local = (minute + offset) % 1440
        return "%02d:%02d  R%03d  Bay %d%s" % (
            local // 60, local % 60, route, bay, "  late" if delayed else "")
    return text


def _weight(density):
    def grams(width, depth, height, actual):
        volume_weight = (width * depth * height * density + 999999) // 1000000
        return max(actual, volume_weight)
    return grams


def _envelope(zero):
    def limits(*samples):
        return min(samples) - zero, max(samples) - zero
    return limits


def _spec(tag):
    if tag == "departures":
        return Struct(">HHBB"), _departure
    if tag == "cartons":
        return Struct(">4H"), _weight
    if tag == "signal":
        return Struct(">8h"), _envelope
    raise ValueError(tag)


def direct(payload):
    tag, frames = payload
    layout, rule = _spec(tag)
    return tuple(tuple(starmap(rule(option), layout.iter_unpack(data)))
                 for option, data in frames)


def _reuse(layout, transform, data, old, values):
    width = layout.size
    size = width * _BLOCK
    # If neither edge survives, decline the block walk for this frame.
    if (min(len(data), len(old)) < 2 * size or
            not (old.startswith(data[:size]) or old.endswith(data[-size:]))):
        return tuple(starmap(transform, layout.iter_unpack(data)))

    delta = len(old) - len(data)
    result = []
    extend = result.extend
    for pos in range(0, len(data), size):
        chunk = data[pos:pos + size]
        if old.startswith(chunk, pos):
            source = pos
        elif delta and pos + delta >= 0 and old.startswith(chunk, pos + delta):
            source = pos + delta
        else:
            extend(starmap(transform, layout.iter_unpack(chunk)))
            continue
        first = source // width
        extend(values[first:first + len(chunk) // width])
    return tuple(result)


def _memo(frames, layout, rule, blocks):
    # Each option has its own record cache and last complete answer.
    by_option = {}
    replies = []
    for option, data in frames:
        prev = by_option.get(option)
        if prev is None:
            transform = cache(rule(option))
            values = tuple(starmap(transform, layout.iter_unpack(data)))
        else:
            transform, old, values = prev
            if old != data:
                if blocks:
                    values = _reuse(layout, transform, data, old, values)
                else:
                    values = tuple(starmap(transform, layout.iter_unpack(data)))
        by_option[option] = transform, data, values
        replies.append(values)
    return tuple(replies)


def strong(payload):
    tag, frames = payload
    layout, rule = _spec(tag)
    return _memo(frames, layout, rule, False)


def optimized(payload):
    tag, frames = payload
    layout, rule = _spec(tag)
    return _memo(frames, layout, rule, True)


def _board(rng):
    layout, _ = _spec("departures")
    times = sorted(rng.randrange(1440) for _ in range(360))
    rows = [(rng.randrange(1, 800), minute, rng.randrange(1, 21), 0) for minute in times]
    offset = rng.choice((-60, 30, 90))
    frames = []
    for revision in range(9):
        if revision:
            start = rng.randrange(len(rows) - 13)
            delay = rng.randrange(2, 20)
            for i in range(start, start + rng.randrange(3, 14)):
                route, minute, bay, _ = rows[i]
                rows[i] = route, (minute + delay) % 1440, bay, 1
        frames.append((offset, b"".join(layout.pack(*row) for row in rows)))
    return "departures", tuple(frames)


def _box(rng, pack):
    return pack(rng.randrange(90, 610), rng.randrange(80, 440),
                rng.randrange(40, 370), rng.randrange(150, 16001))


def _manifest(rng):
    pack = _spec("cartons")[0].pack
    items = [_box(rng, pack) for _ in range(499)]
    frames = []
    for revision in range(9):
        if revision:
            pos = rng.randrange(len(items) - 20)
            count = rng.randrange(3, 19)
            if revision % 2:
                items[pos:pos] = [_box(rng, pack) for _ in range(count)]
            else:
                del items[pos:pos + count]
        frames.append((180, b"".join(items)))
    return "cartons", tuple(frames)


def _channel(rng):
    layout, _ = _spec("signal")
    # Repeated acquisition sweeps with isolated instrument corrections.
    rows = [layout.pack(*(45 * ((8 * i + j) % 300 - 150) + rng.randrange(-99, 100)
                          for j in range(8))) for i in range(431)]
    frames = []
    zero = rng.randrange(-40, 41)
    for revision in range(10):
        if revision == 5:
            zero += 7
        elif revision:
            for pos in rng.sample(range(len(rows)), 2):
                rows[pos] = layout.pack(*(rng.randrange(-80, 81) for _ in range(8)))
        frames.append((zero, b"".join(rows)))
    return "signal", tuple(frames)


def _dispatch(rng):
    pack = _spec("cartons")[0].pack
    stock = [_box(rng, pack) for _ in range(21)]
    fixed = b"".join(rng.choice(stock) for _ in range(45))
    picks = [rng.choice(stock) for _ in range(500)]
    frames = []
    for _ in range(8):
        rng.shuffle(picks)
        frames.append((180, fixed + b"".join(picks)))
    return "cartons", tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"first": _board(rng), "second": _manifest(rng),
            "third": _channel(rng), "adverse": _dispatch(rng)}
