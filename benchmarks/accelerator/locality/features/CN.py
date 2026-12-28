"""True means two adjacent snapshots near midstream share a report edge of up to 64 bytes and a board edge of up to three tickets. False means weaker evidence of reuse. Stable edges can hide a rewritten middle."""


def group(payload):
    if len(payload) < 2:
        return False
    mid = len(payload) // 2
    old, before = payload[mid - 1]
    new, after = payload[mid]
    return (old[:64] == new[:64] or old[-64:] == new[-64:]) and (
        before[:3] == after[:3] or before[-3:] == after[-3:]
    )
