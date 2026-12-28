"""True suggests reuse near the middle of the job. Most of the first eight
tickets also appear in the previous board's first eight, with fewer than
one field edit per two displayed tickets. False means weaker evidence.
One shared bin edit can still change many cards.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    mid = len(frames) // 2
    edits, tickets = frames[mid]
    if 2 * len(edits) >= len(tickets):
        return False
    previous = frames[mid - 1][1][:8]
    sample = tickets[:8]
    return 2 * sum(ticket in previous for ticket in sample) > len(sample)
