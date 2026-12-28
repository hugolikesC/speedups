"""True means at least two of the first, middle and last pending fixtures match
across a central refresh. False means weaker evidence of reuse. Score changes
can still alter court availability even when all three fixtures match.
"""


def group(payload):
    i = len(payload) // 2
    if i == 0:
        return False
    before = payload[i - 1][1]
    after = payload[i][1]
    matches = (before[0] == after[0]) + (before[-1] == after[-1])
    return matches + (before[len(before) // 2] == after[len(after) // 2]) >= 2
