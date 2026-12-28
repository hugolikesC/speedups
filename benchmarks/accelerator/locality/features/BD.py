"""True means most gallery catalogues keep their length and first 64 bytes
across the middle pair of meetings. False means weaker evidence of reuse
or no pair to compare. Equal-length edits farther down can go unnoticed.
"""


def group(payload):
    if len(payload) < 2:
        return False
    mid = len(payload) // 2
    before = payload[mid - 1][0]
    after = payload[mid][0]
    same = sum(len(a) == len(b) and a[:64] == b[:64] for a, b in zip(before, after))
    return 2 * same > len(after)
