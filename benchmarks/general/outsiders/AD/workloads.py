"""Blank one board's readings in a fixed-slot instrument replay."""

from random import Random


def label():
    return (
        "Blank calibration channels in a buffered instrument recording",
        "Blank the same channels in a time-interleaved recording",
    )


def cases(seed):
    rng = Random(seed)

    def pick(size):
        return int(rng.random() * size)

    boards = 6 + pick(5)
    scans = 160 + pick(41)
    depth = 8 + 4 * pick(3)
    omitted = pick(boards)
    low = 8 * omitted + 1
    high = low + 7

    # Each board samples eight channels in order. The two bus modes deliver
    # exactly the same readings in different slot orders.
    levels = [1000000 + pick(14000000) for _ in range(8 * boards)]
    queues = [bytearray() for _ in range(boards)]
    buffered = bytearray()
    interleaved = bytearray()
    for scan in range(scans):
        for port in range(8):
            for board, queue in enumerate(queues):
                i = 8 * board + port
                levels[i] += pick(2049) - 1024
                record = (levels[i] | ((i + 1) << 24)).to_bytes(4, "little")
                queue.extend(record)
                interleaved.extend(record)
        if (scan + 1) % depth == 0 or scan + 1 == scans:
            for queue in queues:
                buffered.extend(queue)
                queue.clear()

    return {
        "ordinary": ("clear", bytes(buffered), low, high),
        "adverse": ("clear", bytes(interleaved), low, high),
    }


def special(payload):
    """Infer one repeated selection pattern, keeping an exact general fallback."""
    operation, data, low, high = payload
    if operation != "clear":
        raise ValueError(operation)
    table = bytes(low) + b"\x01" * (high - low + 1) + bytes(255 - high)
    flags = data[3::4].translate(table)
    first = flags.find(1)
    if first < 0:
        return data
    stop = flags.find(0, first + 1)
    if stop < 0:
        return data[:4 * first] + bytes(4 * (len(flags) - first))

    out = bytearray(data)
    second = flags.find(1, stop + 1)
    pitch = second - first
    # A complete period must contain the first run and no other run.
    if stop <= pitch and 2 * pitch <= len(flags):
        copies = len(flags) // pitch
        limit = copies * pitch
        if flags.startswith(memoryview(flags)[pitch:limit]):
            width = 4 * (stop - first)
            step = 4 * pitch
            if width < copies:
                # One strided assignment for each byte position in the run.
                zeros = bytes(copies)
                for lane in range(4 * first, 4 * stop):
                    out[lane:4 * limit:step] = zeros
            else:
                zeros = bytes(width)
                for start in range(4 * first, 4 * limit, step):
                    out[start:start + width] = zeros
            first = flags.find(1, limit)

    # Partial final batches and irregular channel layouts need no assumptions.
    while first >= 0:
        stop = flags.find(0, first + 1)
        if stop < 0:
            stop = len(flags)
        out[4 * first:4 * stop] = bytes(4 * (stop - first))
        first = flags.find(1, stop + 1)
    return bytes(out)
