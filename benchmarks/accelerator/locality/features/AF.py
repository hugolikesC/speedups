"""True means the first and last revisions replace under a quarter of the
slots on average, leaving most ranking entries intact. False means broader
edits or no revisions. Large changes in the middle can escape this sample.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    edits = len(frames[1]) + len(frames[-1])
    return 2 * edits < len(frames[0])
