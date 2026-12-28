"""True means most sampled revisions retain a nonempty prefix or suffix
of roughly one catalogue record. False means weaker evidence of local
edits. A fixed header can hide a rewrite of the entire body.
"""


def group(payload):
    frames = payload[1]
    pairs = min(3, len(frames) - 1)
    retained = 0
    for i in range(pairs):
        old, new = frames[i], frames[i + 1]
        if old and (old[:128] == new[:128] or old[-128:] == new[-128:]):
            retained += 1
    return pairs > 0 and 2 * retained > pairs
