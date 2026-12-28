"""True means most sampled bulletin revisions retain a nonempty prefix or suffix
of up to 256 bytes, suggesting local fixture edits. False means little evidence
of reuse. A fixed opening schedule can hide a rewrite of the remaining rows.
"""


def group(payload):
    n = len(payload)
    pairs = (1, n // 2, n - 1) if n >= 4 else range(1, n)
    retained = 0
    for i in pairs:
        old, new = payload[i - 1], payload[i]
        if old and (old[:256] == new[:256] or old[-256:] == new[-256:]):
            retained += 1
    return 2 * retained > len(pairs)
