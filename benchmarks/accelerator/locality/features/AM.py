"""True means every sampled revision leaves at least three quarters of trains untouched by the stop edit count. False means this bound fails or no revision exists. Sign changes preserve conflicts. Several edits to one train can overstate disruption."""


def group(payload):
    setup, frames = payload
    trains = len(setup[1])
    if len(frames) < 2:
        return False
    stride = (len(frames) + 3) // 4
    for _, edits in frames[1::stride]:
        if 4 * len(edits) > trains:
            return False
    return True
