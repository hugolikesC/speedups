"""True means the first edit retains more tickets than it removes and inserts combined.
False means less overlap or no edit. Even a small change can shift strip boundaries
through the rest of the queue and limit reuse.
"""


def group(payload):
    if len(payload) < 2:
        return False
    (start, end), replacement, _ = payload[1]
    removed = end - start
    retained = len(payload[0][1]) - removed
    return retained > removed + len(replacement)
