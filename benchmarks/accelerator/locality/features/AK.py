"""True suggests reuse when two revisions near the middle share a timetable
prefix or suffix of up to 128 bytes and the later edit count is below half
the station count. False means weaker evidence. A rewritten interior can
leave both ends unchanged.
"""


def group(payload):
    (roster, _), frames = payload
    mid = len(frames) // 2
    if mid == 0:
        return False
    previous = frames[mid - 1][0]
    current, edits = frames[mid]
    return 2 * len(edits) < len(roster) and (
        previous[:128] == current[:128] or previous[-128:] == current[-128:]
    )
