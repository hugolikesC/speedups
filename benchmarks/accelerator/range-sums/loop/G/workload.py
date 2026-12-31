"""Total squared timing error for two-camera cuts with a retimed second shot."""

from random import Random


SOURCE = "sum((stretch * (finish - cut) - (cut - start) - extra) * (stretch * (finish - cut) - (cut - start) - extra) for finish in range(n) for cut in range(finish) for start in range(cut))"


def generate(seed, n):
    """Select a playback preset and a target difference in output frames."""
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("expected an integer boundary count from 0 through 10**12")
    rng = Random(seed)
    return {"n": n, "stretch": rng.randint(1, 3), "extra": rng.randint(-12, 24)}


def direct(params):
    n = params["n"]
    stretch = params["stretch"]
    extra = params["extra"]
    return sum((stretch * (finish - cut) - (cut - start) - extra) * (stretch * (finish - cut) - (cut - start) - extra) for finish in range(n) for cut in range(finish) for start in range(cut))


def specialist(params):
    n = params["n"]
    if n < 3:
        return 0
    r = params["stretch"]
    e = params["extra"]

    # For durations a and b, sum (r*b - a - e)^2 over ordered boundaries.
    # One marked frame u gives start <= u < cut < finish, or C(n+1,4)
    # choices after adding one to u, cut and finish. Two marks in a
    # give start <= u < v < cut < finish, or C(n+1,5). One per shot
    # gives start <= u < cut <= v < finish, or C(n+2,5).
    # Reversing the timeline exchanges a and b.
    #
    # Divide each moment by C(n,3) symbolically and take out (n+1)/20.
    # The multipliers for a, a*a and a*b are then 5, 2*n-1 and n+2.
    terms = (r*r + 1) * (2*n - 1) - 2*r * (n + 2) - 10*e * (r - 1)
    return n * (n - 1) * (n - 2) * ((n + 1) * terms + 20*e*e) // 120
