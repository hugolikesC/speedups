"""Reconcile a repeating five-batch box office plan by stock balance."""


def solve(state, schedule, ticks):
    if not ticks:
        return state

    left, spare, issued, settled, waste = state
    door = schedule[0][2][-1]
    if ticks == 1:
        return left - door, spare, issued + door, settled, waste

    days, phase = divmod(ticks, 5)
    evening = schedule[1]
    reserved = evening[2][-1]
    day_roll = evening[1][-1]

    # At every boundary these two totals account for all paper. An issue
    # shifts paper between them. A change also brings in a replacement.
    sold = settled + issued
    unsold = left + spare + waste
    if days:
        morning = schedule[4]
        day_reserved = morning[2][-1]
        night_roll = morning[1][-1]
        daily = door + reserved + schedule[2][2][-1] + schedule[3][2][-1] + day_reserved
        sold += days * daily
        unsold += days * (day_roll + night_roll - daily)

        if phase < 2:
            # The last change has loaded a matinee roll. Its reservation
            # replaces the opening count, which need not have matched it.
            left = day_roll - morning[4][-1] - day_reserved
            settled = sold - day_reserved
            waste = unsold - left - night_roll
            if phase:
                left -= door
                day_reserved += door
            return left, night_roll, day_reserved, settled, waste
        spare = night_roll

    # The matinee door sale closes with the opening reservations. All
    # evening sales so far are still on the current roll.
    usable = spare - evening[4][-1]
    if phase >= 3:
        reserved += schedule[2][2][-1]
    if phase == 4:
        reserved += schedule[3][2][-1]
    return usable - reserved, day_roll, reserved, sold + door, unsold - door - usable
