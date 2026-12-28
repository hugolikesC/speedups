"""True suggests reusable ticket history when most sampled blocks match across
a central pair of reports of comparable length. False means weak evidence of
reuse. Long stretches of settled tickets can match across unrelated shifts.
"""


def group(payload):
    if len(payload) < 2:
        return False
    i = len(payload) // 2
    a, b = payload[i - 1][0], payload[i][0]
    n = min(len(a), len(b))
    if 2 * n < max(len(a), len(b)):
        return False
    if n < 384:
        return a[:n] == b[:n]
    mid = (n - 128) // 2
    return ((a[:128] == b[:128]) + (a[mid:mid + 128] == b[mid:mid + 128])
            + (a[n - 128:n] == b[n - 128:n])) >= 2
