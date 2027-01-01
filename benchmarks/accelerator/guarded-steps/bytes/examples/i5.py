"""What are the signed sum and absolute peak of complete little-endian 16-bit samples in a recorder buffer?"""


def solve(data, seed):
    partial = 0
    low = 0
    total = 0
    peak = 0
    for x in data:
        if partial == 0:
            low = x
            partial = 1
        else:
            sample = low + 256 * x
            if sample >= 32768:
                sample -= 65536
            total += sample
            magnitude = -sample if sample < 0 else sample
            if magnitude > peak:
                peak = magnitude
            partial = 0
    return total, peak


def control(data, seed):
    import sys
    if len(data) < 2:
        return 0, 0
    raw = memoryview(data)[:len(data) // 2 * 2]
    if sys.byteorder == "little":
        samples = raw.cast("h")
    else:
        from array import array
        samples = array("h")
        samples.frombytes(raw)
        samples.byteswap()
    return sum(samples), max(max(samples), -min(samples))
