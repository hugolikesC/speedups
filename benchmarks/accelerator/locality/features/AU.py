"""Sample the first sheet edit in each of the last five frames. True means most sampled edits retain a prefix longer than both the removed and inserted text. False means less evidence of reuse. A small edit near the start can still leave a long reusable suffix."""


def group(payload):
    _, frames = payload
    balance = 0
    for edits, changes, plans in frames[-5:]:
        if edits:
            name, start, stop, patch = edits[0]
            balance += 1 if start > max(stop - start, len(patch)) else -1
    return balance > 0
