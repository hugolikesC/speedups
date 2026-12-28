"""True means fewer than one replacement per four display visits in the
sample after the first walk. False means heavier editing or no second
walk. A single gallery policy change can affect many captions, so even
a sparse edit sample can overstate reuse.
"""


def group(payload):
    edits = visits = 0
    for revisions, policies, placements, walk in payload[1][1:5]:
        edits += len(revisions) + len(policies) + len(placements)
        visits += len(walk)
    return 4 * edits < visits
