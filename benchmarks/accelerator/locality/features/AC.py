"""True suggests reuse when most sampled rehearsal revisions match at either end for up to 20 minutes. False means insufficient evidence of continuity. A standard opening or closing sequence can mask a rewritten middle."""


def group(payload):
    tapes = payload[1]
    n = len(tapes)
    steps = (1, n // 2, n - 1) if n > 3 else range(1, n)
    matches = 0
    for i in steps:
        old, new = tapes[i - 1], tapes[i]
        if old[:240] == new[:240] or old[-240:] == new[-240:]:
            matches += 1
    return 2 * matches > len(steps)
