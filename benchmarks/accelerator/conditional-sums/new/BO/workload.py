"""Gross value of timed kayak returns for an opening-time rental event."""

from random import Random


SOURCE = "sum(0 if pause_a*x*x + pause_b*x + pause_c == 0 else (capacity - (held if tour_a*x*x + tour_b*x + tour_c <= 0 else 0)) * (entry + (x + 1) * rate + (premium if peak_a*x*x + peak_b*x + peak_c > 0 else 0)) for x in range(n))"


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**15:
        raise ValueError("invalid number of return slots")
    rng = Random(seed)
    last = max(0, n - 1)
    # A tour uses some of the dock positions during its return window.
    first_tour = last * rng.randint(42, 57) // 100
    last_tour = last * rng.randint(66, 82) // 100
    # The busy period lies strictly between its two boundary indices.
    before_peak = last * rng.randint(18, 31) // 100 - 1
    after_peak = last * rng.randint(60, 74) // 100 + 1
    # Round a staff handover to the nearest slot boundary. A handover
    # at the end of the schedule removes no return slot.
    pause = (n * rng.randint(57, 69) + 50) // 100
    capacity = rng.randint(4, 10)
    return {
        "n": n,
        "capacity": capacity,
        "held": rng.randint(1, capacity - 1),
        "entry": 50 * rng.randint(4, 12),
        "rate": 25 * rng.randint(8, 18),
        "premium": 25 * rng.randint(3, 11),
        "pause_a": 1,
        "pause_b": -2 * pause,
        "pause_c": pause * pause,
        "tour_a": 1,
        "tour_b": -(first_tour + last_tour),
        "tour_c": first_tour * last_tour,
        "peak_a": -1,
        "peak_b": before_peak + after_peak,
        "peak_c": -before_peak * after_peak,
    }


def direct(params):
    n = params["n"]
    capacity = params["capacity"]
    held = params["held"]
    entry = params["entry"]
    rate = params["rate"]
    premium = params["premium"]
    pause_a = params["pause_a"]
    pause_b = params["pause_b"]
    pause_c = params["pause_c"]
    tour_a = params["tour_a"]
    tour_b = params["tour_b"]
    tour_c = params["tour_c"]
    peak_a = params["peak_a"]
    peak_b = params["peak_b"]
    peak_c = params["peak_c"]
    return sum(0 if pause_a*x*x + pause_b*x + pause_c == 0
               else (capacity - (held if tour_a*x*x + tour_b*x + tour_c <= 0 else 0))
               * (entry + (x + 1) * rate
                  + (premium if peak_a*x*x + peak_b*x + peak_c > 0 else 0))
               for x in range(n))
