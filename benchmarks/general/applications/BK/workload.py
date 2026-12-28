"""Most frequent photo keywords in the visible contact sheet."""

from random import Random


_NAME = "Popular photo keywords while browsing contact sheets"


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    n = 4096
    ids = list(range(n))
    for i in range(n - 1, 0, -1):
        j = pick(i + 1)
        ids[i], ids[j] = ids[j], ids[i]

    # Each strip groups photos of one subject. Four strips share an album.
    # Separate ID ranges in the shuffled vocabulary prevent duplicate tags
    # on a single photo. Counts can then be summed across the visible strips.
    strips = []
    for strip in range(48):
        occurrences = []
        for _ in range(14 + pick(11)):
            for j, chance in enumerate((0.68, 0.46, 0.32, 0.21)):
                if rng.random() < chance:
                    occurrences.append(ids[j])
            occurrences.append(ids[4 + 8 * (strip // 4) + pick(8)])
            occurrences.append(ids[100 + 4 * strip + pick(4)])
            if rng.random() < 0.75:
                occurrences.append(ids[292 + pick(n - 292)])
        strips.append(tuple(occurrences))

    def visible(start):
        counts = [0] * n
        for strip in strips[start:start + 4]:
            for tag in strip:
                counts[tag] += 1
        return tuple(counts)

    start = 0
    initial = previous = visible(start)
    batches = [()]  # Opening the keyword panel requests the current ranking.
    for _ in range(47):
        move = pick(10)
        if move < 6:
            start = min(44, start + 1)
        elif move < 8:
            start = max(0, start - 1)
        elif move == 8:
            start = pick(45)
        # Staying on the same selection still requests a panel refresh.
        current = visible(start)
        batches.append(tuple((i, value) for i, value in enumerate(current)
                             if value != previous[i]))
        previous = current
    return {_NAME: (initial, 16, tuple(batches))}


class _Panel:
    """Keep a separate ranking key for each keyword on at least two photos."""

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        n = len(initial)
        self.repeated = {i: i - n * value for i, value in enumerate(initial) if value > 1}
        self.answer = None

    def apply(self, batch):
        if not batch and self.answer is not None:
            return self.answer
        scores, repeated, k = self.scores, self.repeated, self.k
        n = len(scores)
        changed = False
        for i, value in batch:
            if value > 1:
                repeated[i] = i - n * value
                changed = True
            elif scores[i] > 1:
                del repeated[i]
                changed = True
            scores[i] = value

        if len(repeated) >= k:
            if changed or self.answer is None:
                self.answer = tuple(sorted(repeated, key=repeated.__getitem__)[:k])
        else:
            # One-off, unused or negatively scored items can now place.
            self.answer = tuple(sorted(range(n), key=scores.__getitem__, reverse=True)[:k])
        return self.answer


def special(initial, k):
    return _Panel(initial, k)
