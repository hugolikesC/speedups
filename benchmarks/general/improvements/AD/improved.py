"""Select packed records with short-run probes and a shared lane mask."""

from array import array
from itertools import compress

try:
    from zlib import adler32
except ImportError:
    adler32 = None


def _stride(flags, start, limit):
    """Prove a periodic sequence of singleton hits on whole periods only."""
    second = flags.find(255, start + 2, limit)
    if second < 0:
        return 0
    step = second - start
    repeats = (limit - start) // step
    if repeats < 4:
        return 0
    pattern = flags[start:second]
    if not flags.startswith(pattern * 4, start):
        return 0
    return step if flags.startswith(pattern * repeats, start) else 0


def _energy(data, a, b):
    """Sum one nonempty energy span, with an exact 256-sample reduction."""
    if b == a + 1:
        return data[2*a + 1]
    if adler32 is None:
        return sum(data[2*a + 1:2*b:2])
    total = 0
    while b - a > 256:
        total += adler32(data[2*a + 1:2*a + 512:2], 0) & 65535
        a += 256
    return total + (adler32(data[2*a + 1:2*b:2], 0) & 65535)


def _cycles(data, flags):
    result = []
    add = result.append
    find = flags.find
    n = len(flags)
    probe = 0
    a = find(255)
    while a >= 0:
        b = find(0, a + 1)
        if b < 0:
            add((a, n, _energy(data, a, n)))
            break
        if b == a + 1:
            if a >= probe:
                probe = min(n, a + 4096)
                step = _stride(flags, a, probe)
                if step:
                    stop = a + (probe - a) // step * step
                    result.extend(zip(range(a, stop, step), range(b, stop, step),
                                      data[2*a + 1:2*stop:2*step]))
                    a = find(255, stop)
                    continue
            add((a, b, data[2*a + 1]))
        else:
            add((a, b, _energy(data, a, b)))
        a = find(255, b + 1)
    return tuple(result)


def _planes(output, data, alpha, flags, table, a, b):
    """Apply one byte per pixel to the RGB planes. Alpha has a unary map."""
    mask = int.from_bytes(flags[a:b], "little")
    end = 4*b
    for channel in range(3):
        start = 4*a + channel
        values = int.from_bytes(data[start:end:4], "little")
        output[start:end:4] = (values & mask).to_bytes(b - a, "little")
    output[4*a + 3:end:4] = alpha[a:b].translate(table)


def _copy(data, flags, alpha, low, high):
    # A live run either stays at its original offset or appends to the output.
    clear = alpha is not None
    find = flags.find
    n = len(flags)
    a = find(255)
    if a < 0:
        return bytes(len(data)) if clear else b""
    b = find(0, a + 1)
    if b < 0 and a == 0:
        return data

    if clear:
        output = bytearray(len(data))
        dest = memoryview(output)
        source = memoryview(data)
        table = None
        budget = 32
    else:
        chunks = []
        add = chunks.append
        budget = 8

    probe = 0
    while a >= 0:
        if b < 0:
            b = n
        # A failed probe must not trigger another scan of the same window.
        bulk_stop = 0
        if b - a < budget and a >= probe and n - a >= 64:
            probe = min(n, a + 4096)
            step = _stride(flags, a, probe) if b == a + 1 else 0
            words_ok = not clear and array("Q").itemsize == 8
            if step and (words_ok or (clear and array("I").itemsize == 4)):
                bulk_stop = a + (probe - a) // step * step
                if clear:
                    dest.cast("I")[a:bulk_stop:step] = source.cast("I")[a:bulk_stop:step]
                else:
                    words = memoryview(data).cast("Q")
                    add(words[a:bulk_stop:step].tobytes())
            elif (clear or words_ok) and flags.count(b"\xff\x00", a, probe) * budget > probe - a:
                bulk_stop = probe
                if clear:
                    if table is None:
                        table = (bytes(range(low)) + bytes(high - low + 1)
                                 + bytes(range(high + 1, 256)))
                    _planes(output, data, alpha, flags, table, a, probe)
                else:
                    words = memoryview(data).cast("Q")[a:probe]
                    add(array("Q", compress(words, flags[a:probe])).tobytes())
        if bulk_stop:
            b = bulk_stop
        elif clear:
            dest[4*a:4*b] = source[4*a:4*b]
        else:
            add(data[8*a:8*b])
        a = find(255, b)
        if a >= 0:
            b = find(0, a + 1)

    return bytes(output) if clear else b"".join(chunks)


def improved(payload):
    op, data, low, high = payload
    if op == "clear":
        if low == 0 and high == 255:
            return bytes(len(data))
        alpha = data[3::4]
        keep = b"\xff" * low + bytes(high - low + 1) + b"\xff" * (255 - high)
        return _copy(data, alpha.translate(keep), alpha, low, high)
    if op == "orders" or op == "cycles":
        if low == 0 and high == 255:
            if op == "orders":
                return data
            n = len(data) // 2
            return ((0, n, _energy(data, 0, n)),) if n else ()
        take = bytes(low) + b"\xff" * (high - low + 1) + bytes(255 - high)
        if op == "orders":
            return _copy(data, data[4::8].translate(take), None, low, high)
        return _cycles(data, data[::2].translate(take))
    raise ValueError(op)
