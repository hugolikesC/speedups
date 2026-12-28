"""Compare up to three leading render exports in two adjacent middle frames.
True means most sampled exports recur byte for byte, so their captures can
be reused. False means little evidence of reuse. Moving an export outside
the sample can hide a match.
"""


def group(payload):
    if len(payload) < 2:
        return False
    middle = len(payload) // 2
    previous = payload[middle - 1][:3]
    current = payload[middle][:3]
    retained = 0
    for document in current:
        retained += document in previous
    return 2 * retained > len(current)
