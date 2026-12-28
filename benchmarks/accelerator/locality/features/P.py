"""True means sampled refreshes average at most one write per four query input slots.
Each bin update writes both stock and holds. False means heavier edits or no
second frame. One changed bin can still affect many tickets.
"""


def group(payload):
    setup, frames = payload
    slots = 2 * len(setup[0]) + len(setup[3])
    stride = max(1, (len(frames) + 2) // 4)
    sample = frames[1::stride]
    writes = 0
    for counts, shifts, board in sample:
        writes += 2 * len(counts) + len(shifts)
    return bool(sample) and 4 * writes <= slots * len(sample)
