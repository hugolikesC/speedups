"""True means most sampled pairs of successive catalogue drafts retain both 256-byte ends, suggesting local edits. False means little such evidence. Fixed headers and footers can hide extensive changes in the middle."""


def group(payload):
    frames = payload[1]
    n = len(frames)
    positions = (1, n // 2, n - 1) if n >= 4 else range(1, n)
    matches = 0
    for i in positions:
        before = frames[i - 1][0]
        after = frames[i][0]
        if before[:256] == after[:256] and before[-256:] == after[-256:]:
            matches += 1
    return 2 * matches > len(positions)
