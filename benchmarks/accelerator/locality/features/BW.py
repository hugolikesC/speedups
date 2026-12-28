"""True means most sampled edits preserve the first or last 256 exposure
bytes, suggesting local trims. False means weaker evidence of reuse.
An unchanged opening shot can hide extensive edits elsewhere.
"""


def group(payload):
    sheets = payload[1]
    n = len(sheets)
    stops = (1, n // 2, n - 1) if n >= 4 else range(1, n)
    shared = 0
    for i in stops:
        before, after = sheets[i - 1], sheets[i]
        if before[:256] == after[:256] or before[-256:] == after[-256:]:
            shared += 1
    return shared * 2 > len(stops)
