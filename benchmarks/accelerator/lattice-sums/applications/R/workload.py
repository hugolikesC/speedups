"""Total milliseconds to verify separately requested runs of printed labels.

Each run fills a fixed number of consecutive slots in print order. Some
slots on sheet zero can already be printed. For each independent check a
reader loads the sheet containing the run's first label and feeds from the
top through its last label, including those earlier slots. A run spanning
two sheets needs a second load. The reader stops at the last label.

Floor division of the zero-based first and last label positions by sheet
capacity gives sheet numbers y and z. The run splits exactly when y < z.
For example, seven labels starting at slot 23 on a 30-slot sheet end at
slot 29 and need one load. Starting at 24 requires two loads and feeds
31 slots. The load and feed times are synthetic.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    slots = rng.choice((30, 40, 48, 60))
    size = rng.choice((7, 11, 13, 17, 19, 23))
    prior = rng.randrange(slots)
    load = rng.randrange(400, 1601)
    feed = rng.randrange(8, 41)

    # Each size is coprime to every capacity. A cycle visits each start
    # slot once, including size - 1 split runs and slots - size + 1 whole
    # runs. The first 1,000 checks include at least 16 complete cycles.
    left = (size, prior, slots)
    right = (size, prior + size - 1, slots)

    # Already printed on the first sheet of this run = prior + size*x - slots*y.
    base = load + feed * (prior + size)
    tail = (feed * size, -feed * slots, 0, 0, 0, 0, 0, 0, 0)
    return n, left, "<", right, (base + load,) + tail, (base,) + tail


def direct(n, left, rel, right, yes, no):
    """Simulate the reader for the generated first-sheet < last-sheet rule."""
    stride, used, slots = left
    size = right[1] - used + 1
    feed = no[1] // stride
    load = yes[0] - no[0]
    total = 0
    for _ in range(n):
        end = used + size
        total += load + feed * end
        if end > slots:
            total += load
        # The next run immediately follows this one, even on an exact fill.
        used = end % slots
    return total
