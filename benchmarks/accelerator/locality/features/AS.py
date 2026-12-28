"""True means the first two queues have equal length and most sampled tickets
keep their positions. False means little evidence of reuse. Even a stable queue
can need new scores if the plan changes across many zones.
"""


def group(payload):
    if len(payload) < 2:
        return False
    before, after = payload[0][1], payload[1][1]
    if len(before) != len(after):
        return False
    mid = len(before) // 2
    matches = (before[0] == after[0]) + (before[mid] == after[mid])
    return matches + (before[-1] == after[-1]) >= 2
