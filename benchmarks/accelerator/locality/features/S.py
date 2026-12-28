"""Compare up to eight desk sheets by position at the first and last revisions.
True means at least half the sampled positions retain identical bytes. False
means less overlap or no evidence. Reordered sheets can hide unchanged fields.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    same = total = 0
    for i in (1, len(frames) - 1):
        before, after = frames[i - 1][:8], frames[i][:8]
        total += max(len(before), len(after))
        for old, new in zip(before, after):
            same += old == new
    return total > 0 and 2 * same >= total
