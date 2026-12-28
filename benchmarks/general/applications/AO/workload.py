"""Keep a photo library's highest-rated thumbnails in display order."""

from random import Random


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # Most imports are unrated. Four and five stars mark strong selections.
    def rating():
        draw = pick(1000)
        if draw < 650:
            return 0
        if draw < 700:
            return 1
        if draw < 780:
            return 2
        if draw < 910:
            return 3
        if draw < 988:
            return 4
        return 5

    count = 2800 + pick(1001)
    k = 6 * (4 + pick(4))
    scores = [rating() for _ in range(count)]
    initial = tuple(scores)
    batches = []
    for _ in range(10):
        # Every poll of a visible contact sheet reads all 48 ratings.
        start = pick(count - 47)
        for poll in range(5):
            if poll == 2 or (poll and pick(5) == 0):
                photo = start + pick(48)
                stars = 3 + pick(3)
                # Clicking an already selected rating clears it.
                scores[photo] = 0 if scores[photo] == stars else stars
            batches.append(tuple((i, scores[i]) for i in range(start, start + 48)))
        batches.append(())  # No visible thumbnails during page navigation.
    return {"Photo library star rating polls": (initial, k, tuple(batches))}


def _leaders(scores, k):
    if type(scores) is list:
        return tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])

    # Search a packed rating column from five stars down. Each search
    # resumes just past the last matching ID for this rating.
    ids = []
    find = scores.find
    for stars in range(5, -1, -1):
        i = find(stars)
        while i != -1:
            ids.append(i)
            if len(ids) == k:
                return tuple(ids)
            i = find(stars, i + 1)


class _Shortlist:
    def __init__(self, initial, k):
        self.k = k
        if 4 * k <= len(initial) and max(initial) <= 5 and min(initial) >= 0:
            self.scores = bytearray(initial)
        else:
            self.scores = list(initial)
        self.answer = _leaders(self.scores, k)
        self.previous = ()

    def apply(self, batch):
        if not batch or batch == self.previous:
            return self.answer

        scores = self.scores
        last = self.answer[-1]
        cutoff = scores[last]
        refresh = False
        for i, new in batch:
            old = scores[i]
            if old == new:
                continue
            if type(scores) is bytearray and not 0 <= new <= 5:
                scores = self.scores = list(scores)
            scores[i] = new
            # Compare both versions of this photo with the old kth key.
            best = old if old > new else new
            if best > cutoff or (best == cutoff and i <= last):
                refresh = True

        self.previous = batch
        if refresh:
            self.answer = _leaders(scores, self.k)
        return self.answer


def special(initial, k):
    return _Shortlist(initial, k)
