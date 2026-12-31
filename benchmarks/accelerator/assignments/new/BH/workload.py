"""Daily utilization of a fixed rental fleet with two contract lengths."""

NAMES = (
    "short_first", "short_final", "short_service",
    "long_first", "long_middle", "long_final", "long_service", "rental_days",
)
SOURCE = (
    "rental_days += short_first + short_final + long_first + long_middle + long_final\n"
    "short_first, short_final, short_service = short_service, short_first, short_final\n"
    "long_first, long_middle, long_final, long_service = long_service, long_first, long_middle, long_final"
)


def generate(seed):
    """Allocate 72 floor scrubbers to their stages at the opening of a report."""
    state = 1 + (seed * 7919 + 271) % 2147483646

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    short_pool = 18 + draw(31)
    counts = [0] * 7
    for machine in range(72):
        stage = draw(3) if machine < short_pool else 3 + draw(4)
        counts[stage] += 1
    return (*counts, 0)


def direct(state, ticks):
    (short_first, short_final, short_service, long_first, long_middle,
     long_final, long_service, rental_days) = state
    for _ in range(ticks):
        rental_days += short_first + short_final + long_first + long_middle + long_final
        short_first, short_final, short_service = short_service, short_first, short_final
        long_first, long_middle, long_final, long_service = long_service, long_first, long_middle, long_final
    return (short_first, short_final, short_service, long_first, long_middle,
            long_final, long_service, rental_days)
