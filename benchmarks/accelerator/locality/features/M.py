"""True means most sampled nonempty boards also appeared in the preceding revision, allowing search results to be reused. False means weak or absent evidence. Sampling the first six boards at each end can miss a burst of edits midway through the job."""


def group(payload):
    n = len(payload)
    if n < 2:
        return False
    balance = 0
    transitions = (1, n - 1) if n > 2 else (1,)
    for i in transitions:
        previous = payload[i - 1][:6]
        for board in payload[i][:6]:
            if board:
                balance += 1 if board in previous else -1
    return balance > 0
