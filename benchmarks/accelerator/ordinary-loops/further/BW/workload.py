"""Estimate archive bytes for a series of growing invitation print runs.

Each run orders cards, envelopes and seals in full boxes of equal capacity.
The shop saves a colour match score for every possible choice of one box
from each supply, plus a dispatch record for each invitation actually sent.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    per_box = rng.choice((25, 50, 80, 100, 120, 200))
    first = rng.randint(10, 3 * per_box)
    increase = rng.randint((per_box + 5) // 6, per_box // 2)
    score_bytes = rng.choice((1, 2, 4, 8))
    dispatch_bytes = rng.choice((12, 16, 24, 32, 40))
    return n, first, increase, per_box, score_bytes, dispatch_bytes


def total(runs, first, increase, per_box, score_bytes, dispatch_bytes):
    size = 0
    for run in range(runs):
        invitations = first + increase * run
        boxes = (invitations + per_box - 1) // per_box
        size += score_bytes * boxes**3 + dispatch_bytes * invitations
    return size


def check(runs, first, increase, per_box, score_bytes, dispatch_bytes):
    if runs == 0:
        return 0
    last = first + (runs - 1) * increase
    sent = runs * (first + last) // 2
    scores = 0
    # With k boxes of each kind, one more of each adds 3k² + 3k + 1
    # choices. Count that increment for every run above the old capacity.
    for capacity in range(0, last, per_box):
        k = capacity // per_box
        covered = max(0, (capacity - first) // increase + 1)
        scores += (runs - covered) * (3 * k * (k + 1) + 1)
    return scores * score_bytes + sent * dispatch_bytes
