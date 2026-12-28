"""True means the last 96 bytes of the fixture board match across most sampled refreshes. False means less continuity or a single snapshot. Sampling the end tolerates longer scores earlier in the file, but a fixed tail can hide major changes elsewhere."""


def group(payload):
    n = len(payload)
    if n < 2:
        return False
    samples = {1, n // 2, n - 1}
    matches = 0
    for i in samples:
        if payload[i - 1][-96:] == payload[i][-96:]:
            matches += 1
    return 2 * matches > len(samples)
