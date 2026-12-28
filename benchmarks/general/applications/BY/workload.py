"""A vehicle rental depot's reservation preparation board."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    def reservation():
        # Pickup demand clusters around arrival waves, with some off-peak trips.
        if pick(5):
            pickup = (28, 36, 48, 62, 76, 84)[pick(6)] + pick(9) - 4
        else:
            pickup = 20 + pick(76)
        lead = (1, 2, 2, 3, 4, 6)[pick(6)]
        return 96 - pickup + lead

    size = 1280
    initial = tuple(reservation() for _ in range(size))
    batches = []
    for day in range(5):
        if day:
            # The next pickup day occupies all of the same board positions.
            batches.append(tuple((i, reservation()) for i in range(size)))
        for revision in range(4):
            # Positions are sampled without replacement within each import.
            slots = list(range(size))
            changes = []
            for i in range(160 + pick(321)):
                j = i + pick(size - i)
                slots[i], slots[j] = slots[j], slots[i]
                changes.append((slots[i], reservation()))
            batches.append(tuple(changes))
            if revision == 1:
                batches.append(())  # A display refresh between imports.
    return {"Rental reservation preparation queue": (initial, 40, tuple(batches))}


def _leaders(scores, upper, k):
    find = scores.find
    result = []
    for priority in range(upper, -1, -1):
        slot = find(priority)
        while slot >= 0:
            result.append(slot)
            if len(result) == k:
                return tuple(result)
            slot = find(priority, slot + 1)


class _Board:
    __slots__ = ("scores", "k", "reply")

    def __init__(self, initial, k):
        self.k = k
        self.reply = None
        if k <= len(initial) // 2:
            try:
                self.scores = bytearray(initial)
                return
            except (ValueError, OverflowError):
                pass
        self.scores = list(initial)

    def apply(self, batch):
        if not batch and self.reply is not None:
            return self.reply

        scores = self.scores
        if type(scores) is bytearray:
            # The previous leader bounds all unchanged priorities. Capture it
            # before the import, even if that slot is about to be overwritten.
            upper = max(scores) if self.reply is None else scores[self.reply[0]]
            try:
                for slot, score in batch:
                    scores[slot] = score
                    if score > upper:
                        upper = score
            except (ValueError, OverflowError):
                # Replaying replacements in the wider list is idempotent.
                scores = self.scores = list(scores)
            else:
                self.reply = _leaders(scores, upper, self.k)
                return self.reply

        for slot, score in batch:
            scores[slot] = score
        if self.k == 1:
            self.reply = (scores.index(max(scores)),)
        else:
            order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
            self.reply = tuple(order[:self.k])
        return self.reply


def special(initial, k):
    return _Board(initial, k)
