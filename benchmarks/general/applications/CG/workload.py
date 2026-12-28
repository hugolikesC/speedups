"""Maintain a catalog photo shortlist while ratings and captions change."""

from bisect import bisect_left, insort
from collections import defaultdict
from random import Random


def cases(seed):
    draw = Random(seed).random
    sets = 32 + int(9 * draw())
    per_set = 96
    scores = []
    for _ in range(sets * per_set):
        stars = int(3 * (draw() + draw()))
        mark = 0
        if draw() < 0.20:
            if stars >= 4:
                mark = 1
            elif stars <= 1:
                mark = -1
        scores.append(12 * mark + 2 * stars + int(draw() < 0.25))
    initial = tuple(scores)

    # Open the contact sheet, then review each set in capture order.
    batches = [()]
    pending = 0
    for group in range(1, sets + 1):
        end = group * per_set
        edits = []
        fraction = 0.22 + 0.38 * draw()
        for photo in range(end - per_set, end):
            if draw() >= fraction:
                continue
            mark, rest = divmod(scores[photo], 12)
            stars, caption = divmod(rest, 2)
            if draw() < 0.2:
                if mark:
                    mark = 0
                else:
                    mark = 1 if stars >= 3 else -1
            elif stars == 0 or (stars < 5 and draw() < 0.55):
                stars += 1
            else:
                stars -= 1
            scores[photo] = 12 * mark + 2 * stars + caption
            edits.append((photo, scores[photo]))
        batches.append(tuple(edits))

        # Captioning revisits picks and some unmarked photos from recent sets.
        if group % 4 == 0 or group == sets:
            captions = []
            for photo in range(pending, end):
                score = scores[photo]
                if score >= 0 and score % 2 == 0 and (score >= 12 or draw() < 0.15):
                    scores[photo] += 1
                    captions.append((photo, scores[photo]))
            batches.append(tuple(captions))
            pending = end
        if group % 8 == 0:
            batches.append(())

    return {"Catalog photo shortlist during metadata review": (initial, 60, tuple(batches))}


class _Shortlist:
    def __init__(self, initial, k):
        self.k = k
        self.scores = list(initial)
        self._index()

    def _index(self):
        groups = defaultdict(list)
        for photo, score in enumerate(self.scores):
            groups[score].append(photo)
        self.groups = groups
        self.order = None
        self.reply = None

    def apply(self, batch):
        scores = self.scores
        if len(batch) * 2 > len(scores):
            # Rebuild in ID order instead of shifting most of the lists.
            for photo, score in batch:
                scores[photo] = score
            self._index()
        elif batch:
            groups = self.groups
            cutoff = scores[self.reply[-1]] if self.reply is not None else None
            for photo, score in batch:
                old = scores[photo]
                if old == score:
                    continue
                if cutoff is not None and (old >= cutoff or score >= cutoff):
                    self.reply = None
                    cutoff = None

                before = groups[old]
                before.pop(bisect_left(before, photo))
                if not before:
                    del groups[old]
                    self.order = None
                after = groups[score]
                if not after:
                    self.order = None
                insort(after, photo)
                scores[photo] = score

        if self.reply is None:
            if self.order is None:
                self.order = sorted(self.groups, reverse=True)
            result = []
            for score in self.order:
                photos = self.groups[score]
                need = self.k - len(result)
                if len(photos) >= need:
                    result.extend(photos[:need])
                    break
                result.extend(photos)
            self.reply = tuple(result)
        return self.reply


def special(initial, k):
    return _Shortlist(initial, k)
