"""True means fewer than half the fixture cards could change on average
in the first few frames. Each log edit, tip change or court replacement
affects at most one card. False means this count cannot establish a stable
majority. Repeated edits to one fixture can inflate the count.
"""


def group(payload):
    fixtures, frames = payload
    sample = frames[:4]
    changes = 0
    for edits, tips, courts in sample:
        changes += len(edits) + len(tips) + len(courts)
    return 2 * changes < len(fixtures) * len(sample)
