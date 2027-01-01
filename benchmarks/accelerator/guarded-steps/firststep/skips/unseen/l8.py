"""Measure live and vetoed detector ticks with separate acquisition and veto flags."""


def solve(data, seed):
    capture = seed % 2
    veto = seed // 2 % 2
    live = 0
    blocked = 0
    for x in data:
        if x == 248:
            capture = 1
        elif x == 249:
            capture = 0
        elif x == 250:
            veto = 1
        elif x == 251:
            veto = 0
        if capture:
            if veto:
                blocked += 1
            else:
                live += 1
    return live, blocked


def control(data, seed):
    import re
    flags = seed & 3
    spans = [0, 0, 0, 0]
    start = 0
    for marker in re.finditer(rb"[\xf8-\xfb]", data):
        stop = marker.start()
        spans[flags] += stop - start
        start = stop
        code = data[start]
        bit = 1 if code < 250 else 2
        if code & 1:
            flags &= ~bit
        else:
            flags |= bit
    spans[flags] += len(data) - start
    return spans[1], spans[3]
