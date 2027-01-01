"""Timing totals for a recorder whose channels start one tick apart.

A small channel count can still describe a long recording. The first sum
is the numerator of the mean sample time in ticks. The second measures
squared offsets in ticks from the trigger at the centre of channel zero.
"""


def sample_ticks(channels, period):
    total = 0
    for channel in range(channels):
        for sample in range(1000000000):
            total += sample * period + channel
    return total


def squared_offsets(channels):
    total = 0
    for channel in range(channels):
        for tick in range(-250000000, 250000001):
            total += (tick + channel) ** 2
    return total


def witnesses():
    rows = []
    # Pair each reading with the one opposite it across both axes.
    # Their timestamps add to the time of the final reading.
    width = 1000000000
    for channels, period in ((1, 1), (8, 12), (101, 125), (256, 320)):
        last = (width - 1) * period + channels - 1
        expected = width * channels * last // 2
        rows.append((sample_ticks, (channels, period), {}, expected))

    # The positive and negative ticks cancel the cross term of the square.
    # Each channel adds its squared delay once per tick.
    half = 250000000
    width = 2 * half + 1
    centred = half * (half + 1) * width // 3
    for channels in (1, 2, 64, 384):
        delays = (channels - 1) * channels * (2 * channels - 1) // 6
        expected = channels * centred + width * delays
        rows.append((squared_offsets, (), {"channels": channels}, expected))
    return rows
