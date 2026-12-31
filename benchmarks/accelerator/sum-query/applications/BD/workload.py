"""Net weekend rail charges for a club running group excursions."""


SOURCE = "sum(leg[2] * (party[1] * (fare[1] + leg[3]) + party[2] * (fare[2] + leg[3]) + party[3] * fare[3]) for party in parties for leg in legs if party[0] == leg[1] for fare in fares if fare[0] == leg[0])"


def direct(data):
    parties = data["parties"]
    legs = data["legs"]
    fares = data["fares"]
    return sum(leg[2] * (party[1] * (fare[1] + leg[3]) + party[2] * (fare[2] + leg[3]) + party[3] * fare[3]) for party in parties for leg in legs if party[0] == leg[1] for fare in fares if fare[0] == leg[0])


def generate(seed, n):
    """Build n bookings and reversals, their itineraries and a fare sheet."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 booking entries")
    state = (seed + 101) % 2_147_483_646 + 1

    def draw(limit):
        nonlocal state
        state = (16807 * state) % 2_147_483_647
        return state % limit

    outings = (n + 7) // 8
    bands = (n + 5) // 6
    fares = []
    for code in range(bands):
        adult = 50 * (4 + draw(73))
        bike = (0, 0, 125, 200, 300)[draw(5)]
        fares.append((code, adult, adult // 2, bike))

    # A return on the main line, plus a feeder leg each way or just one
    # way for groups with a separate return transfer.
    legs = []
    for outing in range(outings):
        seat = (0, 0, 75, 100, 150)[draw(5)]
        legs.append((draw(bands), outing, 2, seat))
        if len(legs) < n:
            legs.append((draw(bands), outing, 1 + draw(2), 0))

    # Each cancellation reverses one complete, previously issued booking.
    outstanding = [[] for _ in range(outings)]
    parties = []
    for entry in range(n):
        outing = entry % outings
        active = outstanding[outing]
        if len(active) >= 2 and draw(8) == 0:
            adults, children, bikes = active.pop()
            parties.append((outing, -adults, -children, -bikes))
        else:
            adults = 1 + draw(3)
            children = (0, 0, 1, 2, 3)[draw(5)]
            bikes = draw(adults + children + 1)
            active.append((adults, children, bikes))
            parties.append((outing, adults, children, bikes))
    return {"parties": tuple(parties), "legs": tuple(legs), "fares": tuple(fares)}
