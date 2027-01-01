"""Sum train timetable slack using the bound on the feeder length."""


def total(n, initial_leg, next_leg, slack):
    """After four legs the train must be on a repeating shuttle rotation.

    It can be on either half of a round trip. From that position, advances
    of two legs return to it after one to four pairs. Count a rotation once,
    then use its net slack for all complete rotations left in the schedule.
    """
    leg = initial_leg
    seconds = 0
    for _ in range(min(n, 4)):
        seconds += slack[leg]
        leg = next_leg[leg]
    if n <= 4:
        return seconds

    anchor = leg
    rotation = 0
    for length in (2, 4, 6, 8):
        partner = next_leg[leg]
        rotation += slack[leg] + slack[partner]
        leg = next_leg[partner]
        if leg == anchor:
            break

    turns, extra = divmod(n - 4, length)
    seconds += turns * rotation
    for _ in range(extra):
        seconds += slack[leg]
        leg = next_leg[leg]
    return seconds
