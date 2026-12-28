"""True means the first four batches or fewer edit at most a quarter of the
proof board on average. False means broader edits. Counting changed slots
can overstate ranking changes when only the artwork version differs.
"""


def group(payload):
    (_, opening), frames = payload
    sample = frames[:4]
    edits = sum(len(batch) for batch in sample)
    return 4 * edits <= len(opening) * len(sample)
