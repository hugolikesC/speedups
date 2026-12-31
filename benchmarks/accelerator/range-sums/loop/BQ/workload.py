"""Aggregate stopping distance in a model railway brake simulator."""

from random import Random


SOURCE = "sum(scale * (level + 1) * (level + 1 + 2 * (lag + delay)) for level in range(n) for delay in range(level + 2))"


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("speed level count outside the supported range")
    draw = Random(seed).getrandbits
    return {"n": n, "scale": 1 + draw(2), "lag": draw(3)}


def direct(params):
    n, scale, lag = params["n"], params["scale"], params["lag"]
    return sum(scale * (level + 1) * (level + 1 + 2 * (lag + delay)) for level in range(n) for delay in range(level + 2))


def specialist(params):
    n, scale, lag = params["n"], params["scale"], params["lag"]
    # At notch u, pairing delays j and u-j gives a mean distance of
    # 2*scale*u*(u+lag). There are u+1 trials at that notch.
    return scale * n * (n + 1) * (n + 2) * (3 * n + 4 * lag + 1) // 6
