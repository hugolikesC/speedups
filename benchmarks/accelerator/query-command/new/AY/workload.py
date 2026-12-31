"""Paper used to relabel sleeved book sets across possible display layouts."""

SOURCE = "sum(lot[1] * stand[1] * (2 * (lot[2] + lot[3]) + stand[2] + 2 * stand[3]) for lot in sleeves for stand in stands if stand[0] != lot[0])"


def direct(data):
    sleeves = data["sleeves"]
    stands = data["stands"]
    return sum(
        lot[1] * stand[1] * (2 * (lot[2] + lot[3]) + stand[2] + 2 * stand[3])
        for lot in sleeves
        for stand in stands if stand[0] != lot[0]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 book sets")
    state = seed & 0xffffffff

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    # A branch contributes eight sets and eight stands. Two popular
    # sections are always represented, with the rest chosen locally.
    popular = (110, 120)
    subjects = (110, 110, 110, 120, 120, 140, 210, 220, 230, 240, 310, 320)
    fronts = (129, 140, 148, 156, 176, 210, 220)
    rolls = (25, 30, 40, 50)
    sleeves = []
    stands = []
    for i in range(n):
        slot = i % 8
        if slot == 0:
            first_set = draw(2)
            first_stand = draw(2)
        if slot < 2:
            home = popular[(slot + first_set) % 2]
            host = popular[(slot + first_stand) % 2]
        else:
            home = subjects[draw(len(subjects))]
            host = subjects[draw(len(subjects))]
        sleeves.append((home, 1 + draw(5), fronts[draw(len(fronts))], 8 + draw(39)))
        stands.append((host, rolls[draw(len(rolls))], 15 + draw(11), 1 + draw(5)))
    return {"sleeves": tuple(sleeves), "stands": tuple(stands)}
