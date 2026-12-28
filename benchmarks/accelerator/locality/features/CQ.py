"""True means most sampled queue revisions keep at least 32 jobs at one end.
False means limited evidence of reusable print layout. A routine batch of
identical labels at the front can hide a replacement of the rest of the queue.
"""


def group(payload):
    frames = payload[1]
    n = len(frames)
    pairs = (1, n // 2, n - 1) if n >= 4 else range(1, n)
    matches = 0
    for i in pairs:
        old, new = frames[i - 1], frames[i]
        if len(old) >= 32 and (old[:32] == new[:32] or old[-32:] == new[-32:]):
            matches += 1
    return matches * 2 > len(pairs)
