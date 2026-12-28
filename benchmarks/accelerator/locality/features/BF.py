"""True means the first and last schedules have equal nonzero length and
matching requests in the first and last three slots. False means this
evidence for reusing display decisions is absent. Even a stable schedule
can require new decisions after extensive label edits.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    first = frames[0][1]
    last = frames[-1][1]
    if not first or len(first) != len(last):
        return False
    return first[:3] == last[:3] and first[-3:] == last[-3:]
