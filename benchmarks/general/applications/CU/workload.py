"""Live staging priorities for equipment rental reservations."""

from heapq import heapify, heappop
from random import Random


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(n * random())

    def appointment():
        # Seven days, with 40 quarter-hour pickup slots per business day.
        return 96 * pick(7) + pick(40)

    n = 2560 + pick(1025)
    k = 16 + 8 * pick(5)
    transfer = [pick(4) for _ in range(8)]
    counter = [pick(8) for _ in range(n)]
    pickup = [appointment() for _ in range(n)]
    packing = [1 + pick(5) for _ in range(n)]
    pending = [pick(8) != 0 for _ in range(n)]

    def score(i):
        if not pending[i]:
            return -(10 ** 12)
        return packing[i] + transfer[counter[i]] - pickup[i]

    initial = tuple(score(i) for i in range(n))
    batches = []
    for hour in range(4):
        # Desk staff revise collection times, equipment and holds.
        for _ in range(3 + pick(3)):
            batch = []
            chosen = []
            for _ in range(1 + pick(5)):
                i = pick(n)
                while i in chosen:
                    i = pick(n)
                chosen.append(i)
                edit = pick(3)
                if edit == 0:
                    pickup[i] = appointment()
                elif edit == 1:
                    packing[i] = 1 + pick(5)
                else:
                    pending[i] = not pending[i]
                batch.append((i, score(i)))
            batches.append(tuple(batch))

        # A van dispatch revises the transfer allowance for one counter.
        desk = pick(8)
        transfer[desk] += 1 if transfer[desk] == 0 or pick(2) else -1
        batches.append(tuple((i, score(i)) for i in range(n)
                             if pending[i] and counter[i] == desk))

        # Close each pickup window and then poll the board without edits.
        for slot in range(4 * hour, 4 * hour + 4):
            batch = []
            for i in range(n):
                if pending[i] and pickup[i] == slot:
                    pending[i] = False
                    batch.append((i, score(i)))
            batches.append(tuple(batch))
        batches.append(())

    return {"Equipment rental reservation staging board": (initial, k, tuple(batches))}


class _Board:
    """Keep an exact sorted prefix with spare candidates behind the display."""

    __slots__ = ("keys", "k", "capacity", "front", "reply")

    def __init__(self, initial, k):
        n = len(initial)
        # Smaller packed keys rank first. The remainder is always the ID.
        self.keys = [i - n * score for i, score in enumerate(initial)]
        self.k = k
        self.capacity = min(n, max(32, 2 * k))
        self.front = []
        self.reply = ()

    def _select(self):
        limit = self.capacity
        if 4 * limit >= len(self.keys):
            return sorted(self.keys)[:limit]
        heap = self.keys.copy()
        heapify(heap)
        return [heappop(heap) for _ in range(limit)]

    def apply(self, batch):
        keys = self.keys
        n = len(keys)
        front = self.front
        k = self.k
        if not front:
            # The first observable board includes the first batch.
            for i, score in batch:
                keys[i] = i - n * score
            front = self._select()
        else:
            cutoff = front[-1]
            incoming = []
            removed = False
            for i, score in batch:
                old = keys[i]
                new = i - n * score
                if old == new:
                    continue
                keys[i] = new
                if old <= cutoff:
                    removed = True
                if new <= cutoff:
                    incoming.append(new)
            if not removed and not incoming:
                return self.reply

            # All other current keys are strictly beyond the old cutoff.
            if removed:
                front = [x for x in front if keys[x % n] == x]
            if len(front) + len(incoming) < k:
                front = self._select()
            elif incoming:
                front.extend(incoming)
                front.sort()
                del front[self.capacity:]

        self.front = front
        self.reply = tuple(x % n for x in front[:k])
        return self.reply


def special(initial, k):
    return _Board(initial, k)
