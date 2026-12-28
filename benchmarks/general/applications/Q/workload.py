"""Choose high-ink pages for a short run of catalog proofs."""

from heapq import heapify, heappop, heappush
from random import Random


def cases(seed):
    """Thumbnail estimates, followed by four sections at print resolution."""
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    # Facing pages generally share a layout. Scores are mean total CMYK
    # coverage in tenths of a percentage point, rounded for the thumbnails.
    estimates = []
    for _ in range(256):
        layout = pick(10)
        if layout < 2:  # Tables
            center, spread = 160 + pick(240), 60
        elif layout < 8:  # Product grids
            center, spread = 550 + pick(750), 160
        else:  # Photographic spreads
            center, spread = 1450 + pick(850), 140
        for _ in range(2):
            value = center + pick(2 * spread + 1) - spread
            estimates.append(10 * ((value + 5) // 10))

    # The proof desk needs an initial shortlist before any section finishes.
    batches = [()]
    sections = [0, 128, 256, 384]
    while sections:
        start = sections.pop(pick(len(sections)))
        shift = pick(81) - 40
        changes = []
        for page in range(start, start + 128):
            estimate = estimates[page]
            radius = 20 + estimate // 12
            corrected = estimate + shift + pick(2 * radius + 1) - radius
            changes.append((page, max(0, min(4000, corrected))))
        batches.append(tuple(changes))
    return {"High-ink pages for catalog proofs": (tuple(estimates), 8, tuple(batches))}


class _ProofDesk:
    __slots__ = ("keys", "k", "heap", "last")

    def __init__(self, initial, k):
        n = len(initial)
        # Lower keys win. The residue modulo n recovers the page ID.
        self.keys = [i - n * score for i, score in enumerate(initial)]
        self.k = k
        self.heap = None
        self.last = None

    def apply(self, batch):
        if not batch and self.last is not None:
            return self.last

        keys, k = self.keys, self.k
        n = len(keys)
        if 4 * k >= n:
            # A long shortlist asks for much of the full order.
            for i, score in batch:
                keys[i] = i - n * score
            self.last = tuple(sorted(range(n), key=keys.__getitem__)[:k])
            return self.last

        heap = self.heap
        if heap is None or 2 * len(batch) >= n or len(heap) + len(batch) > 2 * n:
            for i, score in batch:
                keys[i] = i - n * score
            heap = self.heap = keys.copy()
            heapify(heap)
        else:
            for i, score in batch:
                key = i - n * score
                if keys[i] != key:
                    keys[i] = key
                    heappush(heap, key)

        chosen = []
        previous = None
        while len(chosen) < k:
            key = heappop(heap)
            # A score can return to an old value. Equal keys are consecutive
            # because we only put selected pages back after the last pop.
            if key != previous:
                i = key % n
                if key == keys[i]:
                    chosen.append(i)
                    previous = key
        for i in chosen:
            heappush(heap, keys[i])
        self.last = tuple(chosen)
        return self.last


def special(initial, k):
    """Create one independent online ranking for a print job."""
    return _ProofDesk(initial, k)
