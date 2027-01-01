"""Sum sample timestamps for the numerator of a mean acquisition time.

A trace has one sample per nanosecond. Read backwards from a fixed end
time, keeping timestamps strictly after the cutoff. A negative cutoff
can include samples from before the trigger at time zero. Even a tiny
cutoff leaves a long trace to process.
"""


def two_milliseconds(cutoff):
    return sum(tick for tick in range(2_000_000, cutoff, -1))


def one_day(cutoff):
    elapsed = 0
    for tick in range(86_400_000_000_000, cutoff, -1):
        elapsed += tick
    return elapsed


def witnesses():
    # There are end - cutoff terms. Adding the sequence to its reversal
    # pairs each term with another to give end + cutoff + 1.
    rows = []
    for trace, end in ((two_milliseconds, 2_000_000), (one_day, 86_400_000_000_000)):
        for cutoff in (-19, 0, 1, 384):
            expected = (end - cutoff) * (end + cutoff + 1) // 2
            if cutoff == 384:
                rows.append((trace, (), {"cutoff": cutoff}, expected))
            else:
                rows.append((trace, (cutoff,), {}, expected))
    return rows
