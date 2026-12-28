"""True means the middle and last frames average less than half an edit per
walk, leaving most walk calculations reusable. False means denser edits or
no second frame. Several edits to one walk can overstate disruption.
"""


def group(payload):
    setup, frames = payload
    if len(frames) < 2:
        return False
    walks = setup[1]
    edits = len(frames[len(frames) // 2]) + len(frames[-1])
    return edits < len(walks)
