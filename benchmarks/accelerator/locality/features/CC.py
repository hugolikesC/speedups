"""True suggests retained questions when the first and last boards match on a
nonempty sample midway through the shorter length. False indicates insufficient
evidence of reuse. Intervening rewrites can go unnoticed.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    first, last = frames[0][0], frames[-1][0]
    span = min(len(first), len(last))
    start = span // 2
    end = min(span, start + 128)
    return span > 0 and first[start:end] == last[start:end]
