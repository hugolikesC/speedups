"""True means the first two manifests share at least two of three sampled row blocks. Short nonempty manifests require exact equality. False indicates weak or missing evidence of reuse. Later revisions may change much more than the first pair."""


def group(payload):
    if len(payload) < 2:
        return False
    before, after = payload[0], payload[1]
    rows = min(len(before), len(after)) // 8
    if rows < 3:
        return rows > 0 and before == after
    block = min(8, rows // 3)
    width = 8 * block
    head = before[:width] == after[:width]
    tail = before[-width:] == after[-width:]
    if head == tail:
        return head
    start = 8 * ((rows - block) // 2)
    return before[start:start + width] == after[start:start + width]
