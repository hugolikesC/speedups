"""True means most of the first five stations retain their label stock, timetable length and first 64 bytes across a middle revision. False means weaker evidence of reuse. Same-length edits past the prefix can go unseen."""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    mid = len(frames) // 2
    before = frames[mid - 1][:5]
    stable = 0
    for (old, stock), (new, ready) in zip(before, frames[mid]):
        if stock == ready and len(old) == len(new) and old[:64] == new[:64]:
            stable += 1
    return 2 * stable > len(before)
