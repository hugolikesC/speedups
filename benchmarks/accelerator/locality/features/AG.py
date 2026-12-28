"""True suggests reuse when the first four revisions after opening have
fewer than one field edit per two requested cards. False means heavier
editing or no sampled cards. A single shared scenery edit can affect
many cues.
"""


def group(payload):
    setup, frames = payload
    edits = cards = 0
    for changes, order in frames[1:5]:
        edits += len(changes)
        cards += len(order)
    return 2 * edits < cards
