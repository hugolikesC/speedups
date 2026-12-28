"""True means most of the first three sheets in revision two also occur
among the first three in revision one, so their searches can be reused.
False means limited evidence of reuse. Later edits may follow a different
pattern.
"""


def group(payload):
    if len(payload) < 2:
        return False
    previous = payload[0][:3]
    current = payload[1][:3]
    return 2 * sum(sheet in previous for sheet in current) > len(current)
