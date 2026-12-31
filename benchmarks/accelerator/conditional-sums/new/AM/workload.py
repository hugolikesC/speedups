"""Total quoted cents across the possible starts of a studio session."""

from random import Random


SOURCE = "sum(session - (set_credit if set_a*x*x + set_b*x + set_c < 0 else quiet_credit if quiet_a*x*x + quiet_b*x + quiet_c <= 0 else 0) + (lamp_fee if sun_a*x*x + sun_b*x + sun_c > 0 else 0) for x in range(n))"


def generate(seed, n):
    draw = Random(seed).randrange

    # The prepared backdrop is available from opening up to removal.
    # Integer starts in that window lie strictly between opening-1 and removal.
    opening = n * (16 + draw(14)) // 100
    removal = n * (40 + draw(10)) // 100
    quiet_first = n * (30 + draw(10)) // 100
    quiet_last = n * (62 + draw(10)) // 100
    sun_first = n * (13 + draw(12)) // 100
    sun_last = n * (76 + draw(12)) // 100

    return {
        "n": n,
        "session": 15000 + 500 * draw(21),
        "set_credit": 3000 + 250 * draw(7),
        "quiet_credit": 1000 + 250 * draw(5),
        "lamp_fee": 1500 + 100 * draw(11),
        "set_a": 1,
        "set_b": 1 - opening - removal,
        "set_c": (opening - 1) * removal,
        "quiet_a": 1,
        "quiet_b": 0 - quiet_first - quiet_last,
        "quiet_c": quiet_first * quiet_last,
        "sun_a": 1,
        "sun_b": 0 - sun_first - sun_last,
        "sun_c": sun_first * sun_last,
    }


def direct(params):
    n = params["n"]
    session = params["session"]
    set_credit = params["set_credit"]
    quiet_credit = params["quiet_credit"]
    lamp_fee = params["lamp_fee"]
    set_a, set_b, set_c = params["set_a"], params["set_b"], params["set_c"]
    quiet_a, quiet_b, quiet_c = params["quiet_a"], params["quiet_b"], params["quiet_c"]
    sun_a, sun_b, sun_c = params["sun_a"], params["sun_b"], params["sun_c"]
    return sum(session - (set_credit if set_a*x*x + set_b*x + set_c < 0 else quiet_credit if quiet_a*x*x + quiet_b*x + quiet_c <= 0 else 0) + (lamp_fee if sun_a*x*x + sun_b*x + sun_c > 0 else 0) for x in range(n))
