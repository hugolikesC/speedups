"""Count samples stored by a recorder with 500 million ticks per second.

Each active channel produces one sample per tick. A short list of channels
or a short sequence of one-second test stages can still cover billions of
ticks. The recorder can enable or disable one channel between stages.
"""


def one_second(channels):
    return sum(1 for channel in range(channels) for tick in range(500_000_000))


def adding_channels(first, stop):
    return sum(
        active for active in range(first, stop) for tick in range(500_000_000)
    )


def closing_channels(channels):
    return sum(
        active for active in range(channels, 0, -1) for tick in range(500_000_000)
    )


def witnesses():
    # Each channel-second contributes exactly one second's worth of ticks.
    # Pairing the first and last stages gives twice the average channel
    # count. The rising run ends at stop - 1 and the falling run ends at 1.
    rate = 500_000_000
    return [
        (one_second, (1,), {}, rate),
        (one_second, (16,), {}, 16 * rate),
        (one_second, (), {"channels": 384}, 384 * rate),
        (adding_channels, (3, 11), {}, 8 * (3 + 10) // 2 * rate),
        (adding_channels, (7,), {"stop": 12}, 5 * (7 + 11) // 2 * rate),
        (adding_channels, (1, 202), {}, 201 * (1 + 201) // 2 * rate),
        (closing_channels, (9,), {}, 9 * (9 + 1) // 2 * rate),
        (closing_channels, (256,), {}, 256 * (256 + 1) // 2 * rate),
    ]
