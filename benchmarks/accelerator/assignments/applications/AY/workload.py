"""Byte offsets of a 16-line read-ahead queue in a printer log."""

from random import Random


NAMES = ("head", "tail", "width0", "width1", "width2")
SOURCE = (
    "head += width0 + 2\n"
    "tail += width1 + 2\n"
    "width0, width1, width2 = width1, width2, width0"
)


def generate(seed):
    rng = Random(seed)
    widths = (rng.randint(22, 38), rng.randint(46, 74), rng.randint(12, 20))
    record_bytes = sum(widths) + 6
    skipped = rng.randrange(4096)
    phase = rng.randrange(3)
    head = skipped * record_bytes + sum(widths[:phase]) + 2 * phase
    width0, width1, width2 = widths[phase:] + widths[:phase]
    tail = head + 5 * record_bytes + width0 + 2
    return head, tail, width0, width1, width2


def direct(state, ticks):
    head, tail, width0, width1, width2 = state
    for _ in range(ticks):
        head += width0 + 2
        tail += width1 + 2
        width0, width1, width2 = width1, width2, width0
    return head, tail, width0, width1, width2
