"""Sample the first edit in each of the first three frames.
True means the unchanged prefixes total more bytes than the sum of the
larger cut or paste per edit. False means less evidence of reuse, including
no sampled edits. Edits near the start can hide large reusable suffixes.
"""


def group(payload):
    prefix = changed = 0
    for edits, _ in payload[1][:3]:
        if edits:
            _, start, end, data = edits[0]
            prefix += start
            changed += max(end - start, len(data))
    return prefix > changed
