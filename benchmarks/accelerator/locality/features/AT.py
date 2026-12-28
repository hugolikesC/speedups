"""True means most of the first three section sheets in the middle revision
match the preceding revision in place. False means little evidence of sheet
reuse. Reordering the same sheets can hide reusable search results.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    mid = len(frames) // 2
    sample = frames[mid][:3]
    matches = sum(a == b for a, b in zip(frames[mid - 1], sample))
    return 2 * matches > len(sample)
