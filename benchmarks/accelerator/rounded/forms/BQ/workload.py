"""Sum cubed position errors in cubic nanometres for an encoder sweep.

An optical stage advances by a signed stride. The encoder reports the
nearest tick, breaking ties toward the larger coordinate. Cubing the
reported position minus the target preserves the direction of each error.
"""

from random import Random as _Random


SOURCE = "sum((pitch*((stride*x + origin + half)//pitch) - stride*x - origin)**3 for x in range(n))"


def generate(seed, n):
    rng = _Random(seed)
    pitch = 2 * rng.randint(12, 30)
    stride = rng.choice((-1, 1)) * rng.randrange(5, 24, 2)
    origin = rng.randint(-50, 50)
    return {"n": n, "pitch": pitch, "half": pitch // 2,
            "origin": origin, "stride": stride}


def typed(params):
    a = params["stride"]
    b = params["origin"] + params["half"]
    d = params["pitch"]
    # The residual is u + v*x + d*y. Expand its cube in total degree order.
    u, v = -params["origin"], -a
    c = (u**3, 3*u*u*v, 3*u*u*d, 3*u*v*v, 6*u*v*d,
         3*u*d*d, v**3, 3*v*v*d, 3*v*d*d, d**3)
    return params["n"], a, b, d, c


def direct(params):
    pitch, half = params["pitch"], params["half"]
    target, stride = params["origin"], params["stride"]
    total = 0
    for _ in range(params["n"]):
        # The lower tick leaves a nonnegative gap even on a reverse sweep.
        _, gap = divmod(target, pitch)
        error = pitch - gap if gap + half >= pitch else -gap
        total += error**3
        target += stride
    return total
