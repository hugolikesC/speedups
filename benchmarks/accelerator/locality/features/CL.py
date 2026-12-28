"""True means most sampled revisions retain the last 128 characters, suggesting repeated floor tasks. False means little such evidence. Heading edits leave this sample intact, but a fixed footer can hide wholesale changes."""


def group(payload):
    n = len(payload)
    if n < 4:
        return n >= 2 and payload[0][-128:] == payload[-1][-128:]
    matches = 0
    for i in (1, n // 2, n - 1):
        matches += payload[i - 1][-128:] == payload[i][-128:]
    return matches >= 2
