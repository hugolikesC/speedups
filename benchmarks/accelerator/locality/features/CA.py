"""True means both 192-character ends match in a majority of sampled
bulletin revisions, suggesting reusable fixture data. False means little
evidence of reuse. Large changes in the middle can leave both ends intact.
"""


def group(payload):
    n = len(payload)
    probes = range(1, n) if n < 4 else (1, n // 2, n - 1)
    stable = 0
    for i in probes:
        old, new = payload[i - 1], payload[i]
        if old[:192] == new[:192] and old[-192:] == new[-192:]:
            stable += 1
    return 2 * stable > len(probes)
