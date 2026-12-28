"""True means each of up to eight refreshes after setup edits fewer than half the
reviews and has fewer than half as many revision edits as shots. False means
a broader batch or no second preview. A single review can affect many strips
if its sequence dominates the queue.
"""


def group(payload):
    (_, reviews, shots, _), frames = payload
    sequences = len(reviews)
    shot_count = len(shots)
    for schedule, publications in frames[1:9]:
        if 2 * len(schedule) >= sequences or 2 * len(publications) >= shot_count:
            return False
    return len(frames) > 1
