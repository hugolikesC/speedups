"""True means the middle revision matches its predecessor at either end
for up to 96 bytes and replaces at most a fifth of the bin and booking
fields. False means weaker evidence of reuse or too few revisions.
A fixed header can hide a large rewrite in the middle.
"""


def group(payload):
    (_, fields, _), frames = payload
    if len(frames) < 2:
        return False
    middle = len(frames) // 2
    before = frames[middle - 1][0]
    ledger, updates = frames[middle]
    return len(updates) * 5 <= len(fields) and (
        before[:96] == ledger[:96] or before[-96:] == ledger[-96:]
    )
