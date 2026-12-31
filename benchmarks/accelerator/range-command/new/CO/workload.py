"""Aggregate placement scores for one training day in a rotating roster."""

from random import Random


SOURCE = (
    "sum(cover + weight * (day - handover) * (day - handover) "
    "for handover in range(n) for spill in range(handover + 1) "
    "for day in range(handover + spill + 1))"
)


def generate(seed, n):
    rng = Random(seed)
    return {"n": n, "cover": rng.randint(2, 30), "weight": rng.randint(1, 8)}


def direct(params):
    n = params["n"]
    cover = params["cover"]
    weight = params["weight"]
    return sum(cover + weight * (day - handover) * (day - handover)
               for handover in range(n)
               for spill in range(handover + 1)
               for day in range(handover + spill + 1))


def specialist(params):
    n = params["n"]
    common = n * n * (n + 1)
    return common * (6 * params["cover"] + params["weight"] * (n * n - 1)) // 12
