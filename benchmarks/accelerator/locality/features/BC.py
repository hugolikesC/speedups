"""True means fewer than one field edit per two requested signs across up to
three frames after the first, suggesting reusable proofs. False means denser
edits or no sampled signs. Even with few edits, new queues may share no titles.
"""


def group(payload):
    edits = signs = 0
    for queue, changes in payload[1][1:4]:
        signs += len(queue)
        edits += len(changes)
    return 2 * edits < signs
