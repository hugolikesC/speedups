"""Compare up to six leading gallery sheets across the middle revision.
True means a majority recur in the previous sample, even if reordered.
False means little evidence of whole-sheet reuse. Heading edits can hide
repeated label text.
"""


def group(payload):
    if len(payload) < 2:
        return False
    middle = len(payload) // 2
    previous = payload[middle - 1][:6]
    current = payload[middle][:6]
    return 2 * sum(sheet in previous for sheet in current) > len(current)
