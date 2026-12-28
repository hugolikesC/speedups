"""True suggests local edits when most adjacent pairs in the first four
timetables match at either end over up to 128 bytes. False means little
evidence of reuse. A fixed opening schedule can hide a large rewrite.
"""


def group(payload):
    n = min(len(payload), 4)
    matches = 0
    for i in range(1, n):
        old, new = payload[i - 1], payload[i]
        if old[:128] == new[:128] or old[-128:] == new[-128:]:
            matches += 1
    return n > 1 and 2 * matches > n - 1
