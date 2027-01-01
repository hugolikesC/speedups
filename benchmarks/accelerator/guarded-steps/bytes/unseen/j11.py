"""Total complete signed little-endian weather readings while excluding the missing-value marker."""


def solve(data, seed):
    half = 0
    low = 0
    valid = 0
    total = 0
    missing = 0
    for x in data:
        if half == 0:
            low = x
            half = 1
        else:
            value = 256 * x + low
            if value >= 32768:
                value -= 65536
            if value == -32768:
                missing += 1
            else:
                valid += 1
                total += value
            half = 0
    return valid, total, missing, half


def control(data, seed):
    from array import array
    from sys import byteorder

    values = array("h")
    tail = len(data) % 2
    values.frombytes(memoryview(data)[:len(data) - tail])
    if byteorder == "big":
        values.byteswap()
    missing = values.count(-32768)
    return len(values) - missing, sum(values) + missing * 32768, missing, tail
