"""True means most sampled edits preserve a prefix longer than both the cut
and the insertion. False includes ties and empty samples. Only the first edit
per revision counts, so a later rewrite in the same revision can be missed.
"""


def group(payload):
    balance = 0
    for edits in payload[1][1:7]:
        if edits:
            name, begin, end, insert = edits[0]
            balance += 1 if begin > max(end - begin, len(insert)) else -1
    return balance > 0
