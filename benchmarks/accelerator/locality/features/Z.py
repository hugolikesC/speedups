"""True means most sampled cue sheet revisions match the prior sheet on
the first or last 128 bytes (whole sheet if shorter). False means little
evidence for word count reuse. A fixed header can mask a full rewrite.
"""


def group(payload):
    frames = payload[1]
    n = len(frames)
    sample = (1, n // 2, n - 1) if n >= 4 else range(1, n)
    matches = 0
    for i in sample:
        before = frames[i - 1][0]
        after = frames[i][0]
        if before[:128] == after[:128] or before[-128:] == after[-128:]:
            matches += 1
    return 2 * matches > len(sample)
