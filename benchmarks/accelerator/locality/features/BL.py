"""True suggests reuse when the middle pair of exports shares its first
or last 256 bytes. False means neither end matches or no pair exists.
Unchanged display rows can hide a replacement of the entire exhibit list.
"""


def group(payload):
    _, frames = payload
    if len(frames) < 2:
        return False
    middle = len(frames) // 2
    before = frames[middle - 1][0]
    after = frames[middle][0]
    return before[:256] == after[:256] or before[-256:] == after[-256:]
