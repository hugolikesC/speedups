"""Synthetic fixed-offset clocks for a time display and a bank of digit widgets."""
from json.encoder import encode_basestring_ascii
from operator import itemgetter
from random import Random
from struct import calcsize


def _labels(names):
    ordered = tuple(sorted(names))
    take = None
    if ordered != names:
        index = {name: i for i, name in enumerate(names)}
        take = itemgetter(*(index[name] for name in ordered))
    labels = [encode_basestring_ascii(name) for name in ordered]
    width = len(labels[0])
    return labels, take, width if all(len(key) == width for key in labels) else 0


def _layout(labels, cell):
    return "[" + ",".join("[" + key + "," + cell + "]" for key in labels) + "]\n"


def _fallback(labels, token):
    return _layout((key.replace("%", "%%") for key in labels), token)


class FaceWriter:
    """Copy independent eight-byte ASCII clock faces into a fixed JSON layout."""

    def __init__(self, names):
        labels, self.take, width = _labels(names)
        stride = width + 14  # Includes both quotes around the time and the comma.
        if not width or stride % 8 or calcsize("Q") != 8:
            self.cells = None
            self.pattern = _fallback(labels, '"%s"')
            return
        self.buffer = bytearray(_layout(labels, '"00:00:00"'), "ascii")
        first = width + 4
        stop = first + stride * (len(labels) - 1) + 8
        # A Q view gives a copy unit of eight bytes. No numeric conversion.
        span = memoryview(self.buffer)[first:stop]
        self.cells = span.cast("Q")[::stride // 8]

    def encode(self, values):
        if self.take is not None:
            values = self.take(values)
        if self.cells is None:
            return (self.pattern % values).encode("ascii")
        packed = "".join(values).encode("ascii")
        self.cells[:] = memoryview(packed).cast("Q")
        return bytes(self.buffer)


class DigitWriter:
    """Patch single integer digits. An equal frame may reuse the immutable reply."""

    def __init__(self, names):
        labels, self.take, width = _labels(names)
        self.previous = self.reply = None
        if not width:
            self.buffer = None
            self.pattern = _fallback(labels, "%d").encode("ascii")
            return
        self.buffer = bytearray(_layout(labels, "0"), "ascii")
        self.first = width + 3
        self.stride = width + 5
        self.ascii = bytes.maketrans(bytes(range(10)), b"0123456789")

    def encode(self, values):
        if values == self.previous:
            return self.reply
        digits = self.take(values) if self.take is not None else values
        if self.buffer is None:
            result = self.pattern % digits
        else:
            self.buffer[self.first::self.stride] = bytes(digits).translate(self.ascii)
            result = bytes(self.buffer)
        self.previous, self.reply = values, result
        return result


def _label(offset):
    hours, minutes = divmod(abs(offset), 60)
    sign = "-" if offset < 0 else "+"
    return f"UTC{sign}{hours:02d}{minutes:02d}"


def _face(seconds):
    minutes, second = divmod(seconds, 60)
    hours, minute = divmod(minutes, 60)
    return f"{hours % 24:02d}:{minute:02d}:{second:02d}"


def _wall(offsets, draw):
    ordered = sorted(offsets, key=_label)
    names = tuple(map(_label, ordered))
    start = 7 * 86400 - 30 - int(30 * draw())
    frames = [tuple(_face(start + tick + 60 * offset) for offset in ordered)
              for tick in range(150)]
    return names, frames, FaceWriter


def _widgets(offsets, draw):
    # Include the two extremes, UTC, and a few fractional hours on every board.
    fixed = (-720, -210, 0, 345, 765, 840)
    choices = [offset for offset in offsets if offset not in fixed]
    choices.sort(key=lambda _: draw())
    ordered = sorted([*fixed, *choices[:18]], key=_label)
    names = tuple(f"{_label(offset)}/{i}" for offset in ordered for i in range(5))
    start = 7 * 1440 - 5 - int(16 * draw())
    frames = []
    for tick in range(160):
        utc = start + (15 * tick) // 60
        digits = []
        for offset in ordered:
            day, local = divmod(utc + offset, 1440)
            hour, minute = divmod(local, 60)
            digits.extend((day % 7 + 1, hour // 10, hour % 10, minute // 10, minute % 10))
        frames.append(tuple(digits))
    return names, frames, DigitWriter


def cases(seed: int):
    draw = Random(seed).random
    offsets = list(range(-720, 841, 60))
    offsets.extend((-570, -210, -150, 210, 270, 330, 345, 390, 525, 570, 630, 690, 765))
    return {"world-clocks": _wall(offsets, draw), "weekday-digits": _widgets(offsets, draw)}
