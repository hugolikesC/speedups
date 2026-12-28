"""True means most of the first three revisions repeat a nonempty prefix of up to eight trip requests and retain the first or last 64 export bytes. False means weaker evidence of reuse. A platform change outside the sample can still affect many cards."""


def group(payload):
    revisions = payload[1:4]
    matches = 0
    for (old, prior), (new, trips) in zip(payload, revisions):
        if trips and trips[:8] == prior[:8]:
            if old[-64:] == new[-64:] or old[:64] == new[:64]:
                matches += 1
    return 2 * matches > len(revisions)
