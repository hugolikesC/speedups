"""True predicts reuse if the first update changes at most one field per two
proof slots and keeps a sampled prefix or suffix. False suggests less reuse.
A fixed header can hide a rewrite, and one press update can affect many jobs."""


def group(payload):
    (_, k, _), frames = payload
    if len(frames) < 2:
        return False
    before = frames[0][0]
    after, changes = frames[1]
    if 2 * len(changes) > k:
        return False
    n = min(128, len(before) // 2, len(after) // 2) or 1
    return before[:n] == after[:n] or before[-n:] == after[-n:]
