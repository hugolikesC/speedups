"""Count each heading edit as the average number of bays per trail.
True suggests most signs survive the middle revision. False suggests
wider edits or no revision. One popular trail can affect far more bays
than the average predicts.
"""


def group(payload):
    (headings, titles, _, _), frames = payload
    if len(frames) < 2:
        return False
    banners, names, moves = frames[len(frames) // 2]
    trails, bays = len(headings), len(titles)
    # Scale by trail count to keep the estimate exact in integer arithmetic.
    edits = len(banners) * bays + (len(names) + len(moves)) * trails
    return 2 * edits < bays * trails
