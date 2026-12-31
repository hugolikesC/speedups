"""Scheduled rider-metres in timed sections of cycling circuits."""

SOURCE = "sum((wave[1] - wave[2]) * wave[3] * (sector[1] - sector[2]) for wave in waves for sector in sectors if sector[0] == wave[0])"


def direct(data):
    waves = data["waves"]
    sectors = data["sectors"]
    return sum((wave[1] - wave[2]) * wave[3] * (sector[1] - sector[2])
               for wave in waves for sector in sectors if sector[0] == wave[0])


def generate(seed, n):
    """Build an archive of start waves and sectors for individual circuits."""
    state = 1 + seed % 2147483646

    def draw(limit):
        # Fixed integer recurrence keeps the archive reproducible.
        nonlocal state
        state = (48271 * state) % 2147483647
        return state * limit // 2147483647

    def batch(available, later):
        # Reserve three to nine rows for each remaining circuit.
        if not later:
            return available
        low = max(3, available - 9 * later)
        high = min(9, available - 3 * later)
        return low + draw(high - low + 1)

    circuits = max(1, (n + 3) // 6)
    waves = []
    sectors = []
    for route in range(circuits):
        code = 1000 + route
        later = circuits - route - 1
        wave_count = batch(n - len(waves), later)
        sector_count = batch(n - len(sectors), later)
        for _ in range(wave_count):
            entries = 20 + draw(101)
            withdrawals = draw(1 + entries // 10)
            laps = 1 + draw(5)
            waves.append((code, entries, withdrawals, laps))
        for ordinal in range(1, sector_count + 1):
            metres = 600 + draw(2801)
            neutral = 30 + draw(271) if draw(4) == 0 else 0
            sectors.append((code, metres, neutral, ordinal))

    # Start lists arrive independently of the route book's circuit order.
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        waves[i], waves[j] = waves[j], waves[i]
    return {"waves": tuple(waves), "sectors": tuple(sectors)}
