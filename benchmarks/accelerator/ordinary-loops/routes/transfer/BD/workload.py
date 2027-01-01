"""How many milliseconds does a mechanical octal counter take to read out?

A probe visits each significant wheel in turn, taking a fixed time to
engage and one pulse interval per notch indicated. Internal zeros still
require engagement. Leading zeros are skipped and the initial zero reading
is silent. Both timings vary with the simulated mechanism.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    engage_ms = rng.randint(12, 35)
    pulse_ms = rng.randint(2, 9)
    return n, engage_ms, pulse_ms


def total(n, engage_ms, pulse_ms):
    elapsed = 0
    for reading in range(n):
        remaining = reading
        while remaining:
            remaining, digit = divmod(remaining, 8)
            elapsed += engage_ms + digit * pulse_ms
    return elapsed


def check(n, engage_ms, pulse_ms):
    wheels = 0
    pulses = 0
    for reading in range(1, n):
        digits = oct(reading)[2:]
        wheels += len(digits)
        pulses += sum(map(int, digits))
    return wheels * engage_ms + pulses * pulse_ms
