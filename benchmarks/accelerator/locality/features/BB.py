"""True means the middle and last revisions leave a majority of stations
untouched on average. False means broader edits or no revisions. Many title
edits can make a stable ranking look busy because titles always use one row.
"""


def group(payload):
    frames = payload[1]
    if len(frames) == 1:
        return False
    middle = frames[len(frames) // 2]
    return len(middle) + len(frames[-1]) < len(frames[0])
