"""True estimates that at most a quarter of slots change labels, including
no early edits. False suggests broader changes. The first nonempty batch
among the first three supplies the sample. Different labels can have equal
widths, so this can overestimate ranking changes.
"""


def group(payload):
    (_, cards), frames = payload
    for edits in frames[:3]:
        if not edits:
            continue
        if 4 * len(edits) <= len(cards):
            return True
        sample = edits[:6]
        changed = sum(cards[i][2] != card[2] for i, card in sample)
        return 4 * len(edits) * changed <= len(cards) * len(sample)
    return True
