"""True when the first four proof edits preserve more bytes in untouched
prefixes than they remove and insert combined. False means weaker evidence
of scan reuse. A small edit near the start can hide a long reusable suffix.
"""


def group(payload):
    preserved = 0
    changed = 0
    for proof, begin, end, insert, changes, tickets in payload[1][:4]:
        preserved += begin
        changed += end - begin + len(insert)
    return preserved > changed
