"""Sum the edited fractions of galleries, exhibits and labels per frame.
True means the first three frames average less than half the labels at risk,
assuming evenly distributed copies. False means wider edits or no frames.
Overlapping edits and unchanged headers can inflate the estimate.
"""


def group(payload):
    (galleries, exhibits, labels, _), frames = payload
    g, e, n = len(galleries), len(exhibits), len(labels)
    sample = frames[:3]
    total = 0
    for dates, proofs, checks in sample:
        total += len(dates) * e * n + len(proofs) * g * n + len(checks) * g * e
    return 2 * total < len(sample) * g * e * n
