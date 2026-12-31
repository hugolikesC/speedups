"""Synthetic voltage sensor calibration runs and review windows."""

from random import Random


_CODES = 8_388_608  # Magnitude of the most negative signed 24-bit code.
_STEP_NV = 250


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("n must be positive and q nonnegative")
    rng = Random(seed)
    gain_ppm = rng.choice((-1, 1)) * rng.randint(80, 320)
    offset = rng.randint(-35_000, 35_000)
    drift = rng.randint(-55_000, 55_000)
    duration = max(1, n - 1)

    rows = []
    for tick in range(n):
        reference = rng.randrange(-_CODES, _CODES) * _STEP_NV
        gain_error = (reference * gain_ppm + 500_000) // 1_000_000
        noise = rng.randrange(16_001) - rng.randrange(16_001)
        error = gain_error + offset + drift * tick // duration + noise
        rows.append((reference, error))

    requests = []
    for _ in range(q):
        length = rng.randint((n + 1) // 2, n)
        left = rng.randint(0, n - length)
        right = left + length
        mode = rng.randrange(32)
        if mode < 4:  # Snap the voltage cursors to observed readings.
            lo, hi = sorted((rows[left][0], rows[right - 1][0]))
        elif mode == 4:
            lo, hi = -2_147_483_648, 2_147_483_647
        else:
            span = rng.randint(_CODES // 2, 2 * _CODES)
            lo = rng.randint(-_CODES, _CODES - span) * _STEP_NV
            hi = lo + span * _STEP_NV
            if mode == 5:
                lo, hi = hi, lo
            elif mode == 6:
                hi = lo
            elif mode == 7:
                right = left
        requests.append((left, right, lo, hi))
    return tuple(rows), tuple(requests)
