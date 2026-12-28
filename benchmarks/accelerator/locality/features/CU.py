"""True suggests reuse when the first four revisions together have fewer
than one field replacement per two print slots. False covers heavier edits
or no sampled slots. One site diversion can still change many labels.
"""


def group(payload):
    edits = slots = 0
    for changes, queue in payload[1][1:5]:
        edits += len(changes)
        slots += len(queue)
    return 2 * edits < slots
