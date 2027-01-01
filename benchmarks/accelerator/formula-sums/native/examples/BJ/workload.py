"""Budget room hire for a growing music rehearsal programme.

In week x, starting at zero, the studio can offer only whole rehearsal
slots. Both available and requested minutes grow by the same amount each
week. Requests start half a slot ahead, so every local slot is booked and
at most one extra booking needs a partner studio. The result is the cost
in cents of all local and partner slots over n weeks.
"""

from random import Random


SOURCE = (
    "sum(rate * ((gain*x + room)//slot) + hire "
    "if (gain*x + room)//slot < (gain*x + booked)//slot "
    "else rate * ((gain*x + room)//slot) for x in range(n))"
)


def generate(seed, n, h):
    rng = Random(seed)
    slot = rng.choice((60, 90, 120))
    gain = rng.choice((slot // 3, slot // 2))
    room = rng.randint(4, 12) * slot + 5 * rng.randrange(slot // 5)
    rate = 100 * rng.randint(18, 35)
    return SOURCE, {
        "n": n,
        "slot": slot,
        "gain": gain,
        "room": room,
        "booked": room + slot // 2,
        "rate": rate,
        "hire": rate + 100 * rng.randint(5, 15),
    }


def direct(params):
    room = params["room"]
    booked = params["booked"]
    slot = params["slot"]
    gain = params["gain"]
    rate = params["rate"]
    hire = params["hire"]
    cost = 0
    for _ in range(params["n"]):
        available = room // slot
        requests = booked // slot
        cost += available * rate
        if requests > available:
            cost += hire
        room += gain
        booked += gain
    return cost
