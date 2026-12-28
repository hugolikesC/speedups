"""Compare the first three train sheets across two adjacent drafts near the middle.
True means most sampled sheets are unchanged and eligible for search reuse.
False means fewer repeats or insufficient data. Edits concentrated later in the
roster can make the sample overstate reuse.
"""


def group(payload):
    frames = payload[1]
    middle = len(frames) // 2
    if middle == 0:
        return False
    before, after = frames[middle - 1], frames[middle]
    count = min(3, len(before))
    unchanged = 0
    for i in range(count):
        unchanged += before[i] == after[i]
    return 2 * unchanged > count
