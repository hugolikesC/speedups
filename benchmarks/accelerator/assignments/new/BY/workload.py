"""Weekly reservation and cash ledger for a cloud rendering studio."""

from random import Random


NAMES = ("held", "starts", "second", "expires", "ramp", "gpu_weeks", "balance")
SOURCE = (
    "held += starts\n"
    "gpu_weeks += held\n"
    "balance += 500000 - 8400 * held - 2500 * (starts - expires)\n"
    "held -= expires\n"
    "second, expires = starts, second\n"
    "starts += ramp"
)


def generate(seed):
    rng = Random(seed)
    base = rng.randint(8, 25)
    starts = rng.randint(2, 19)
    second = rng.randint(2, 16)
    expires = rng.randint(2, 16)
    ramp = rng.randint(0, 3)
    gpu_weeks = rng.randint(400, 12000)
    balance = rng.randint(50000, 900000)
    return base + second + expires, starts, second, expires, ramp, gpu_weeks, balance


def direct(state, ticks):
    held, starts, second, expires, ramp, gpu_weeks, balance = state
    for _ in range(ticks):
        held += starts
        gpu_weeks += held
        balance += 500000 - 8400 * held - 2500 * (starts - expires)
        held -= expires
        second, expires = starts, second
        starts += ramp
    return held, starts, second, expires, ramp, gpu_weeks, balance
