"""Quarter-hour dispatches from two stages of a shipping dock."""

from random import Random


NAMES = ("loading", "staged", "next_wave", "following_wave", "shipped", "carton_minutes")
SOURCE = """carton_minutes += 15 * (loading + staged)
shipped += loading
loading, staged = staged, next_wave
next_wave, following_wave = following_wave, next_wave"""


def generate(seed):
    """Start a reporting period with two batches already on the dock."""
    rng = Random(seed)
    loading = rng.randint(0, 160)
    staged = rng.randint(0, 160)
    large = rng.randint(80, 160)
    small = rng.randint(16, 64)
    waves = (large, small) if rng.randrange(2) else (small, large)
    return (loading, staged, *waves, 0, 0)


def direct(state, ticks):
    loading, staged, next_wave, following_wave, shipped, carton_minutes = state
    for _ in range(ticks):
        carton_minutes += 15 * (loading + staged)
        shipped += loading
        loading, staged = staged, next_wave
        next_wave, following_wave = following_wave, next_wave
    return loading, staged, next_wave, following_wave, shipped, carton_minutes
