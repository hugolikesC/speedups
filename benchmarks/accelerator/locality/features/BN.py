"""True means fewer than one field edit per two panel requests across the
first five frames after the initial preview. False covers denser edits or
no sampled requests. A single gallery edition change can alter many labels.
"""


def group(payload):
    requests = edits = 0
    for panels, changes in payload[1][1:6]:
        requests += len(panels)
        edits += len(changes)
    return 2 * edits < requests
