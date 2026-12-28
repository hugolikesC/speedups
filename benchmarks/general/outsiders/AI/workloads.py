"""Archive binary equipment traces as count and value byte pairs."""

from random import Random


def label():
    return (
        "Archive a day of conveyor run status sampled once per minute",
        "Archive busy parcel sorter beams sampled once per second",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def conveyor():
        # A line works one or two eight-hour shifts, with batch changeovers.
        day = bytearray(1440)
        start = 360 + pick(91)
        close = start + 480 * (1 + pick(2))
        while start < close:
            stop = min(close, start + 45 + pick(91))
            day[start:stop] = b"\x01" * (stop - start)
            start = stop + 6 + pick(17)
        return bytes(day)

    def beam():
        # A parcel covers the sensor, followed by a gap before the next one.
        samples = bytearray()
        covered = pick(2)
        while len(samples) < 900:
            seconds = 1 + pick(3 if covered else 7)
            samples.extend(bytes((covered,)) * seconds)
            covered = 1 - covered
        return bytes(samples[:900])

    return {
        "ordinary": ("pack", tuple(conveyor() for _ in range(6))),
        "adverse": ("pack", tuple(beam() for _ in range(6))),
    }


def _encode(data):
    if not data:
        return b""
    out = bytearray()
    push = out.append

    # On a sparse binary trace the next opposite bit ends the entire run.
    # Check the complete alphabet before relying on this property.
    if (len(data) >= 64 and data.count(b"\x00\x01", 0, 64) < 4
            and not data.strip(b"\x00\x01")):
        start = 0
        while start < len(data):
            value = data[start]
            end = data.find(1 - value, start + 1)
            if end < 0:
                end = len(data)
            length = end - start
            while length > 255:
                push(255)
                push(value)
                length -= 255
            push(length)
            push(value)
            start = end
    else:
        # A dense, short or nonbinary trace needs only a running counter.
        value = data[0]
        length = 0
        for sample in data:
            if sample != value or length == 255:
                push(length)
                push(value)
                value = sample
                length = 0
            length += 1
        push(length)
        push(value)
    return bytes(out)


def special(payload):
    operation, streams = payload
    if operation != "pack":
        raise ValueError("expected pack")
    return tuple(_encode(stream) for stream in streams)
