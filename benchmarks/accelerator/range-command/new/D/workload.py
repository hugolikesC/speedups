"""Squared mark distances for camera calibration with joined gauge strips."""

from random import Random


SOURCE = "sum((pitch * (mark - left - 1) + inset) * (pitch * (mark - left - 1) + inset) for left in range(n) for right in range(left + 1) for mark in range(left + right + 2))"


def generate(seed, n):
    rng = Random(seed)
    pitch = rng.choice((10, 12, 15, 20, 25, 30, 40))
    return {"n": n, "pitch": pitch, "inset": rng.randint(1, pitch - 1)}


def direct(params):
    n = params["n"]
    pitch = params["pitch"]
    inset = params["inset"]
    return sum(
        (pitch * (mark - left - 1) + inset) * (pitch * (mark - left - 1) + inset)
        for left in range(n)
        for right in range(left + 1)
        for mark in range(left + right + 2)
    )


def specialist(params):
    n = params["n"]
    p = params["pitch"]
    s = params["inset"]
    # At distance k cells out from the join, starting with k = 0,
    # the left mark s-p*(k+1) occurs (n-k)*(n+1+k)/2 times.
    # The right mark s+p*k occurs (n-k)*(n+1-k)/2 times.
    # After factoring out (n-k)/2 the cubic terms cancel. Summing
    # (n-k) times 1, k and k*k from 0 to n-1 gives respectively
    # n*(n+1)/2, n*(n+1)*(n-1)/6 and n*n*(n+1)*(n-1)/12.
    factor = (n + 2) * p * (n * p - 2 * s) + 6 * s * s
    return n * (n + 1) * (n + 1) * factor // 12
