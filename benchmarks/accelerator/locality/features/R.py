"""True suggests local edits when at least two of three sampled board updates
preserve the first or last 128 bytes. False indicates little evidence of reuse.
A shared header or footer can make unrelated boards look similar.
"""


def group(payload):
    n = len(payload)
    if n < 2:
        return False
    matches = 0
    for i in (1, n // 2, n - 1):
        old, new = payload[i - 1], payload[i]
        if old[:128] == new[:128] or old[-128:] == new[-128:]:
            matches += 1
    return matches >= 2
