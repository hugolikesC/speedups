"""Synthetic orchestral part metadata for duration reports."""

from itertools import accumulate, islice
from random import Random


# Each figure fills a four-beat bar at 480 ticks per quarter note.
_FIGURES = (
    ((1920,), (960, 960), (1440, 480), (960, 480, 480)),
    ((480,) * 4, (720, 240) * 2, (480, 240, 240) * 2),
    ((240,) * 8, (160,) * 12, (240, 120, 120) * 4, (120,) * 16),
)
_BANDS = ((0, 240), (240, 480), (480, 960), (960, 1921))


def _bars(rng, remaining):
    ensemble = rng.randrange(10, 25)
    while remaining:
        tempo = rng.choice((60, 72, 84, 90, 96, 108, 120, 132, 144))
        denominator = 480 * tempo * 100
        active = rng.randrange(4, ensemble + 1)
        texture = rng.choice(_FIGURES)
        release = rng.choice(((45, 66), (70, 86), (88, 101)))
        for measure in range(rng.choice((4, 8, 8, 12, 16))):
            # Most parts follow the passage texture, with independent backing parts.
            figures = tuple(
                rng.choice(texture if rng.randrange(4) else rng.choice(_FIGURES))
                for _ in range(active)
            )
            bar = tuple(
                (ticks, (ticks * 60_000_000 * rng.randrange(*release)
                         + denominator // 2) // denominator)
                for figure in figures
                for ticks in figure
            )[:remaining]
            yield measure, bar
            remaining -= len(bar)
            if not remaining:
                return


def _reviews(rng, rows, cuts, marks):
    bars = len(cuts) - 1
    while True:
        scope = rng.randrange(10)
        if scope == 0:
            left, right = 0, len(rows)
        elif scope < 5:
            passage = rng.randrange(len(marks) - 1)
            left, right = cuts[marks[passage]], cuts[marks[passage + 1]]
        else:
            width = min(bars, rng.choice((1, 2, 2, 4, 4, 8)))
            start = rng.randrange(bars - width + 1)
            left, right = cuts[start], cuts[start + width]

        report = rng.randrange(5)
        if report == 0:
            for low, high in _BANDS:
                yield left, right, low, high
        elif report == 1:
            yield left, right, 0, 1921
        else:
            ticks = rows[rng.randrange(left, right)][0]
            yield left, right, ticks, ticks + 1


def generate(seed, n, q):
    """Return written lengths with sounding times, then rehearsal selections."""
    if n < 1 or q < 0:
        raise ValueError("Expected n >= 1 and q >= 0")
    rng = Random(seed)
    bars = tuple(_bars(rng, n))
    rows = tuple(note for _, bar in bars for note in bar)
    cuts = (0,) + tuple(accumulate(len(bar) for _, bar in bars))
    marks = tuple(i for i, (measure, _) in enumerate(bars) if measure == 0)
    requests = tuple(islice(_reviews(rng, rows, cuts, marks + (len(bars),)), q))
    return rows, requests
