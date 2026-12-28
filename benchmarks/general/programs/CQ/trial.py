"""Reuse unchanged records between successive immutable byte snapshots."""

from functools import lru_cache
from random import Random
from struct import iter_unpack, pack


def _gray(data):
    # Integer approximation to luma, rounded to the nearest byte.
    return bytes((77 * r + 150 * g + 29 * b + 128) >> 8
                 for r, g, b in iter_unpack("BBB", data))


def _order(data):
    return bytes(max(0, target - stock - arriving)
                 for stock, arriving, target in iter_unpack("BBB", data))


def _clock(data):
    return b"".join(b"%02d:%02d" % divmod(minute, 60)
                    for minute, in iter_unpack("<H", data))


def _operation(tag):
    # Input stride, output stride and the same bulk kernel for every method.
    if tag == "rgb":
        return 3, 1, _gray
    if tag == "stock":
        return 3, 1, _order
    if tag == "time":
        return 2, 5, _clock
    raise ValueError("unknown operation")


def direct(payload):
    tag, pages = payload
    _, _, render = _operation(tag)
    return tuple(render(page) for page in pages)


def strong(payload):
    tag, pages = payload
    width, _, render = _operation(tag)
    step = 16 * width
    block = lru_cache(maxsize=256)(render)
    answers = []
    for page in pages:
        answers.append(b"".join([block(page[i:i + step])
                                 for i in range(0, len(page), step)]))
    return tuple(answers)


def _patch(pages, width, stride, render):
    """One previous result. The first and last changed bits delimit a repair."""
    unit = width * 8
    last_size = -1
    answers = []
    for page in pages:
        n = len(page)
        if n > 8192:
            answers.append(render(page))
            last_size = -1
            continue
        current = int.from_bytes(page, "little")
        if n != last_size:
            result = render(page)
        else:
            delta = current ^ previous
            if delta:
                first = ((delta & -delta).bit_length() - 1) // unit
                stop = (delta.bit_length() - 1) // unit + 1
                if (stop - first) * width * 8 >= n * 7:
                    result = render(page)
                else:
                    middle = render(page[first * width:stop * width])
                    result = result[:first * stride] + middle + result[stop * stride:]
        answers.append(result)
        previous = current
        last_size = n
    return tuple(answers)


def optimized(payload):
    tag, pages = payload
    return _patch(pages, *_operation(tag))


def label():
    return ("Grayscale previews of a palette during local color edits",
            "Replenishment quantities after inventory updates",
            "Departure board times during timetable adjustments",
            "Grayscale previews during a full palette crossfade")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def colors():
        return bytes(pick(256) for _ in range(3 * 144))

    # Paint over a short contiguous selection of palette slots.
    palette = bytearray(colors())
    paint = [bytes(palette)]
    for _ in range(23):
        count = 1 + pick(4)
        start = pick(145 - count)
        palette[3 * start:3 * (start + count)] = bytes(pick(256)
                                                      for _ in range(3 * count))
        paint.append(bytes(palette))

    # Incoming deliveries and sales change individual product records.
    stock = bytearray()
    for _ in range(128):
        stock.extend((pick(64), pick(16), 16 + pick(48)))
    inventory = [bytes(stock)]
    for _ in range(27):
        pos = 3 * pick(128)
        if pick(3):
            stock[pos] = max(0, stock[pos] - 1 - pick(8))
        else:
            stock[pos + 1] = 1 + pick(16)
        inventory.append(bytes(stock))

    # Slots stay in route order. Short groups may be delayed together.
    minutes = [pick(1440) for _ in range(112)]
    schedule = [pack("<112H", *minutes)]
    for _ in range(29):
        count = 1 + pick(3)
        start = pick(113 - count)
        delay = 1 + pick(30)
        for i in range(start, start + count):
            minutes[i] = (minutes[i] + delay) % 1440
        schedule.append(pack("<112H", *minutes))

    # A global blend changes almost every record between snapshots.
    a, b = colors(), colors()
    fade = tuple(bytes(((23 - step) * x + step * y) // 23 for x, y in zip(a, b))
                 for step in range(24))
    return {"first": ("rgb", tuple(paint)),
            "second": ("stock", tuple(inventory)),
            "third": ("time", tuple(schedule)),
            "adverse": ("rgb", fade)}
