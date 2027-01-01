"""Equipment reserve in microdollars for archiving a batch of audio files.

The manifest groups files by the smallest fixed storage record they fit.
Each file needs a primary copy and an offsite copy. An existing array
covers a prefix of the primary records. The first overflow requires one
host adapter. Media costs are prorated by allocated MiB on each copy.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Short clips, stereo mixes and multitrack masters all occur in the batch.
    clips = n * rng.randint(15, 40) // 100
    mixes_end = n * rng.randint(60, 85) // 100
    larger = ("if", "<", 0, 1, -mixes_end, 128, 512)
    record_mib = ("if", "<", 0, 1, -clips, 32, larger)

    funded = rng.randrange(n + 1)
    backup = rng.randint(9, 19)
    primary = rng.randint(20, 42)
    rate = ("if", "<", 0, 1, -funded, backup, backup + primary)
    # Pay for the adapter once, or never if the existing array suffices.
    dollars = rng.randint(95, 285)
    adapter = ("if", "==", 0, 1, -funded, ("*", dollars, 1_000_000), 0)
    return n, ("+", ("*", record_mib, rate), adapter)


def direct(n, expr):
    _, storage, adapter = expr
    _, record, rate = storage
    clips, small, larger = -record[4], record[5], record[6]
    mixes_end, medium, large = -larger[4], larger[5], larger[6]
    funded, backup = -rate[4], rate[5]
    primary = rate[6] - backup
    adapter_dollars = adapter[5][1]

    total = 0
    for position in range(n):
        if position < clips:
            mib = small
        elif position < mixes_end:
            mib = medium
        else:
            mib = large
        total += mib * backup
        if position >= funded:
            total += mib * primary
        if position == funded:
            total += adapter_dollars * 1_000_000
    return total
