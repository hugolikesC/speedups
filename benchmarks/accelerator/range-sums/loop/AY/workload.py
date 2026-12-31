"""Rotational inertia of identical model ships on a stepped turntable."""

from random import Random


SOURCE = "sum(mass * (pitch * pitch * (slot - tier) * (slot - tier) + (front + tread * tier) * (front + tread * tier)) for tier in range(n) for slot in range(2 * tier + 1))"


def generate(seed, n):
    """Use grams and millimetres, with a signed offset from the spindle."""
    draw = Random(seed).randrange
    return {
        "n": n,
        "mass": draw(20, 181),
        "pitch": 5 * draw(22, 51),
        "front": 5 * draw(-50, 11),
        "tread": 5 * draw(9, 25),
    }


def direct(params):
    n = params["n"]
    mass = params["mass"]
    pitch = params["pitch"]
    front = params["front"]
    tread = params["tread"]
    return sum(
        mass * (
            pitch * pitch * (slot - tier) * (slot - tier)
            + (front + tread * tier) * (front + tread * tier)
        )
        for tier in range(n)
        for slot in range(2 * tier + 1)
    )


def specialist(params):
    n = params["n"]
    mass = params["mass"]
    pitch = params["pitch"]
    front = params["front"]
    tread = params["tread"]

    # For tier t, the lateral indices -t through t have squared sum
    # t(t+1)(2t+1)/3. Over the display, sum(t*t) across occupied
    # slots is therefore three times the lateral squared sum minus sum(t).
    count = n * n
    lateral6 = count * (count - 1)
    tier6 = (count - n) * (4 * n + 1)
    return mass * (
        (pitch * pitch + 3 * tread * tread) * lateral6
        + tread * (2 * front - tread) * tier6
        + 6 * front * front * count
    ) // 6
