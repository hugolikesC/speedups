"""Count returns to a parcel sorting lane within a given range of scan gaps.

Each integer label identifies the destination lane of one parcel. The gap
is the difference in scan positions since the last parcel for that lane.
Consecutive parcels have gap one. Both limits count, and the first scan
for each lane has no gap. The total counts qualifying scans across all lanes.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    lanes = range(1, rng.randint(12, 28) + 1)
    busy = rng.sample(lanes, 4)
    min_gap = rng.randint(2, 4)
    max_gap = rng.randint(9, 18)
    labels = []
    # Some parcels arrive in small lots. Busy lanes get extra traffic.
    while len(labels) < n:
        lane = rng.choice(busy if rng.randrange(3) == 0 else lanes)
        lot = rng.choice((1, 1, 1, 2, 2, 3))
        labels.extend([lane] * min(lot, n - len(labels)))
    return labels, min_gap, max_gap


def total(labels, min_gap, max_gap):
    last = {}
    count = 0
    for position, label in enumerate(labels):
        previous = last.get(label)
        if previous is not None and min_gap <= position - previous <= max_gap:
            count += 1
        last[label] = position
    return count


def check(labels, min_gap, max_gap):
    count = 0
    for lane in set(labels):
        scans = [i for i, label in enumerate(labels) if label == lane]
        for start, end in zip(scans, scans[1:]):
            if start + min_gap <= end <= start + max_gap:
                count += 1
    return count
