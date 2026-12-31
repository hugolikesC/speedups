"""Closed-form advancement for the three-generation full archive."""


def advance(state, schedule, ticks):
    if not ticks:
        return state

    feeds, pending, newest, middle, oldest, retained, written = state
    discrepancy = retained - newest - middle - oldest
    live = newest + pending
    weeks, tail = divmod(ticks, 7)

    # Monday, Tuesday plus Wednesday, Thursday plus Friday.
    mon, tue, wed = schedule[0][2], schedule[1][1], schedule[2][2]
    thu, fri = schedule[3][1], schedule[4][2]
    a, a0 = mon[0], mon[-1]
    b, b0 = tue[0] + wed[0], tue[-1] + wed[-1]
    c, c0 = thu[0] + fri[0], thu[-1] + fri[-1]

    if weeks:
        sat, sun = schedule[5][1], schedule[6][1]
        d, d0 = sat[0] + sun[0], sat[-1] + sun[-1]
        growth = schedule[6][0][-1]
        rate = a + b + c + d
        intake = rate * feeds + a0 + b0 + c0 + d0
        pairs = weeks * (weeks - 1) // 2

        # In a week the three saves include Monday's arrivals three times,
        # the next two days twice and the next two once. Weekend intake
        # first appears in the following week's starting total.
        weight = 3 * a + 2 * b + c
        writes0 = 3 * live + weight * feeds + 3 * a0 + 2 * b0 + c0
        written += weeks * writes0 + pairs * (
            3 * intake + growth * (weight + (weeks - 2) * rate)
        )
        live += weeks * intake + pairs * growth * rate
        feeds += weeks * growth

        # Recover only the old copies that survive the partial week.
        if tail < 5:
            last = feeds - growth
            pending = last * d + d0
            newest = live - pending
            if tail < 3:
                middle = newest - (last * c + c0)
                if not tail:
                    oldest = middle - (last * b + b0)

    if tail:
        monday = live + feeds * a + a0
        if tail < 3:
            written += monday
            newest, middle, oldest = monday, newest, middle
        else:
            wednesday = monday + feeds * b + b0
            if tail < 5:
                written += monday + wednesday
                newest, middle, oldest = wednesday, monday, newest
            else:
                friday = wednesday + feeds * c + c0
                written += monday + wednesday + friday
                newest, middle, oldest = friday, wednesday, monday
        if tail & 1:
            pending = 0
        else:
            row = schedule[tail - 1][1]
            pending = feeds * row[0] + row[-1]

    retained = discrepancy + newest + middle + oldest
    return feeds, pending, newest, middle, oldest, retained, written
