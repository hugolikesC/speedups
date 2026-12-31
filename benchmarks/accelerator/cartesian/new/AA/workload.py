"""Compare hydraulic power estimates across pump readings and sensor fits."""

from random import Random


def _reading(rng):
    # Differential pressure in kPa and nominal delivery in mL/s.
    rise = rng.randrange(1500, 8001, 50)
    nominal = rng.choice((60, 75, 90, 105))
    delivered = nominal - rise // 900 + rng.randint(-1, 1)
    reference_mw = rise * delivered

    inlet = rng.randint(90, 110)
    outlet_gauge = inlet + rise + rng.randint(-10, 10)
    inlet_gauge = inlet + rng.randint(-2, 2)
    flow_meter = delivered + rng.choice((-1, 0, 0, 0, 1))
    return outlet_gauge, inlet_gauge, flow_meter, reference_mw


def _fit(rng):
    # Offset and gain move together to keep a midrange reference nearly fixed.
    dp = rng.randint(-4, 4)
    dq = rng.randint(-10, 10)
    pressure_zero = -5000 * dp + rng.randint(-2000, 2000)
    flow_zero = -80 * dq + rng.randint(-120, 120)
    return 1000 + dp, pressure_zero, 1000 + dq, flow_zero


def _formula():
    outlet, inlet, flow, reference = (("col", 0, i) for i in range(4))
    gain_p, zero_p, gain_q, zero_q = (("col", 1, i) for i in range(4))
    pascals = ("+", ("*", ("-", outlet, inlet), gain_p), zero_p)
    microlitres_per_second = ("+", ("*", flow, gain_q), zero_q)
    nanowatts = ("*", pascals, microlitres_per_second)
    error = ("-", nanowatts, ("*", 1_000_000, reference))
    return "*", error, error


def generate(seed, n):
    """Return operating records, paired calibration fits and squared error."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    readings = tuple(_reading(rng) for _ in range(n))
    fits = tuple(_fit(rng) for _ in range((n + 3) // 4))
    return (readings, fits), _formula()
