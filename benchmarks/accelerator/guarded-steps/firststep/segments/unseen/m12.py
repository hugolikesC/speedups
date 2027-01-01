"""Compute the byte size of count-value run encoding with a configurable packet limit."""


def solve(data, seed):
    cap = 32 + seed % 224
    previous = -1
    length = 0
    packets = 0
    for x in data:
        if previous != x or length == cap:
            packets += 1
            previous = x
            length = 1
        else:
            length += 1
    return 2 * packets


def control(data, seed):
    import operator
    import re
    if not data:
        return 0
    cap = 32 + seed % 224
    runs = 1 + sum(map(operator.ne, data, data[1:]))
    if len(data) > cap:
        pattern = rb"(.)\1{%d,}" % cap
        for match in re.finditer(pattern, data, re.DOTALL):
            runs += (match.end() - match.start() - 1) // cap
    return 2 * runs
