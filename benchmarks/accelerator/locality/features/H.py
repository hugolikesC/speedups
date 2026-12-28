"""True means most of up to 64 slots kept identical tickets at midstream.
False includes a lone snapshot. Reordering can hide reusable matches."""


def group(payload):
    if len(payload) < 2:
        return False
    mid = len(payload) // 2
    before = payload[mid - 1][1]
    after = payload[mid][1]
    n = len(before)
    slots = range(0, n, (n + 63) // 64)
    kept = 0
    for i in slots:
        kept += before[i] == after[i]
    return 2 * kept > len(slots)
