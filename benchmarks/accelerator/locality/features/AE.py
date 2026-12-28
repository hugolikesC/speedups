"""True means the first and last rehearsal sheet revisions each preserve a prefix or suffix of up to 256 bytes, suggesting local edits. False means limited evidence of reuse. Stable edges can hide changes to every scene in the middle."""


def group(payload):
    sheets = payload[1]
    if len(sheets) < 2:
        return False
    for before, after in ((sheets[0], sheets[1]), (sheets[-2], sheets[-1])):
        width = min(256, len(before) // 2, len(after) // 2)
        if before[:width] != after[:width] and before[-width:] != after[-width:]:
            return False
    return True
