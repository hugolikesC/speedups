"""True means most sampled desk ledgers match across two central snapshots.
False means little evidence of reuse. One bulk refresh can hide later repeats."""


def group(payload):
    if len(payload) < 2:
        return False
    mid = len(payload) // 2
    a, b = payload[mid - 1], payload[mid]
    if len(a) < 3:
        return bool(a) and a == b
    first, last = a[0] == b[0], a[-1] == b[-1]
    if first == last:
        return first
    desk = len(a) // 2
    return a[desk] == b[desk]
