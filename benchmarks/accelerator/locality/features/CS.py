"""Compare short runs of ticket slots across early, middle and late refreshes.
True means most sampled runs stayed intact. False means fewer matches or
no refresh to compare. Long runs of free slots can hide changes elsewhere.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    mid = len(frames) // 2
    start = max(0, len(frames[mid]) // 2 - 64)
    early = frames[0][:128] == frames[1][:128]
    middle = frames[mid - 1][start:start + 128] == frames[mid][start:start + 128]
    late = frames[-2][-128:] == frames[-1][-128:]
    return early + middle + late >= 2
