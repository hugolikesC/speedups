"""Count qualifying parcel returns at the boundaries of runs of one lane.

Within a run every gap is one. Only its first parcel can need the end
position of a previous run. For long streams, packing the lane numbers
as bytes also checks whether a small table can hold those positions.
Other integer labels work with a dictionary.
"""

from operator import eq


def total(labels, min_gap, max_gap):
    if type(labels) not in (list, tuple, bytes, bytearray):
        labels = tuple(labels)
    n = len(labels)
    if n < 2 or max_gap < 1 or min_gap >= n or min_gap > max_gap:
        return 0
    adjacent = min_gap <= 1
    if adjacent and max_gap >= n - 1:
        return n - len(set(labels))
    if max_gap == 1:
        following = iter(labels)
        next(following)
        return sum(map(eq, labels, following))

    # Only pay for a full byte table once there are at least as many
    # scans as possible slots. A failed conversion leaves labels intact.
    if n >= 256:
        try:
            labels = bytes(labels)
        except (ValueError, OverflowError, TypeError):
            pass
    if type(labels) is bytes and n >= 256:
        ends = [-max_gap] * 256
    else:
        ends = dict.fromkeys(labels, -max_gap)
        if len(ends) == n:
            return 0

    count = 0
    scans = iter(labels)
    previous = next(scans)
    lower = min_gap - 1
    for end, lane in enumerate(scans):
        if lane == previous:
            if adjacent:
                count += 1
            continue
        # The new parcel is at end + 1, so this difference is gap - 1.
        # Unseen lanes give at least max_gap and fail the upper test.
        ends[previous] = end
        if lower <= end - ends[lane] < max_gap:
            count += 1
        previous = lane
    return count
