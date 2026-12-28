"""True means most of the first eight queue sheets in the second snapshot
match the first snapshot at the same positions. False means little such
evidence. Reordering sheets can hide reusable search results."""


def group(payload):
    if len(payload) < 2:
        return False
    sample = payload[1][:8]
    same = 0
    for old, new in zip(payload[0], sample):
        same += old == new
    return 2 * same > len(sample)
