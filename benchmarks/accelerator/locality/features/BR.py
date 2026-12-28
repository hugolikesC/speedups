"""True suggests local shot edits when most sampled revision pairs share a 256-byte prefix or suffix. False suggests broader changes or too little history. A fixed header can hide a rewritten shot list."""


def group(payload):
    frames = payload[1]
    n = len(frames)
    if n < 2:
        return False
    shared = 0
    for i in (1, n // 2, n - 1):
        before = frames[i - 1][0]
        after = frames[i][0]
        if before[:256] == after[:256] or before[-256:] == after[-256:]:
            shared += 1
    return shared >= 2
