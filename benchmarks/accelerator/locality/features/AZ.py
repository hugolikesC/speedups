"""True means most sampled section documents match across the middle revision.
False means weaker or missing evidence of reuse. A booking count change in an
unsampled section can still force the entire graph to be rebuilt.
"""


def group(payload):
    frames = payload[1]
    mid = len(frames) // 2
    if mid == 0:
        return False
    before, after = frames[mid - 1], frames[mid]
    n = len(before)
    if n < 3:
        return n > 0 and before == after
    matches = (before[0] == after[0]) + (before[-1] == after[-1])
    return matches + (before[n // 2] == after[n // 2]) >= 2
