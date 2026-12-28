"""True means fewer than one field edit per two queued proof cards across
up to four refreshes after the first frame. False means heavier editing or
no sampled cards. A single board switch can still change every card.
"""


def group(payload):
    changes = cards = 0
    for edits, queue in payload[1][1:5]:
        changes += len(edits)
        cards += len(queue)
    return 2 * changes < cards
