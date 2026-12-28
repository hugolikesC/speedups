"""Largest rise from an earlier byte sample to a later one."""

from random import Random


def _scan(data):
    low, high, rise = 256, -1, 0
    for sample in data:
        if sample > high:
            high = sample
        if sample < low:
            low = sample
        elif sample - low > rise:
            rise = sample - low
    return low, high, rise


def _merge(left, right):
    lo1, hi1, rise1 = left
    lo2, hi2, rise2 = right
    return min(lo1, lo2), max(hi1, hi2), max(rise1, rise2, hi2 - lo1)


class _Rise:
    __slots__ = ()

    def apply(self, data):
        if len(data) < 256:
            return _scan(data)

        low = 0
        while low not in data:
            low += 1
        high = 255
        while high not in data:
            high -= 1

        rise = 0
        stop = len(data)
        for base in range(low, high):
            if stop == 0 or high - base <= rise:
                break
            start = data.find(base, 0, stop)
            if start < 0:
                continue

            # For endpoints in [start, stop), the running minimum is base.
            # A short interval costs at most one small temporary slice.
            if stop - start < 256:
                rise = max(rise, max(data[start:stop]) - base)
            else:
                for peak in range(high, base + rise, -1):
                    if data.find(peak, start, stop) >= 0:
                        rise = peak - base
                        break
            stop = start
        return low, high, rise


def special(scan, merge):
    return _Rise()


def _signal(pick, length):
    samples = bytearray()
    level = 4 + pick(248)
    while len(samples) < length:
        target = 4 + pick(248)
        width = min(length - len(samples), 96 + pick(641))
        for i in range(width):
            samples.append(level + (target - level) * i // width + pick(9) - 4)
        level = target
    return bytes(samples)


def _edit(pick, data, remove, replacement):
    at = pick(len(data) - remove + 1)
    return data[:at] + replacement + data[at + remove:]


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    documents = []
    for _ in range(4):
        data = _signal(pick, 16000 + pick(513))
        documents.append(data)
        for limit in (16, 256, 1536):
            # One transient close to either end of the sample range.
            amplitude = pick(16)
            if pick(2):
                amplitude = 255 - amplitude
            data = _edit(pick, data, 1, bytes([amplitude]))
            documents.append(data)

            count = 1 + pick(limit)
            data = _edit(pick, data, 0, _signal(pick, count))
            documents.append(data)

            for size in (2 + pick(63), 2048 + pick(4097)):
                data = _edit(pick, data, size, _signal(pick, size))
                documents.append(data)

            # Remove as many samples as were inserted, at a fresh location.
            data = _edit(pick, data, count, b'')
            documents.append(data)
    return {"signal-rise": (_scan, _merge, documents)}
