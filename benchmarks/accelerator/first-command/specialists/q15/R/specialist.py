"""Aggregate freight accounts by departure, then handle a partial week."""


def solve(state, schedule, ticks):
    first, second, third, shipped, nights, billed = state
    weeks, tail = divmod(ticks, 7)

    if weeks:
        mon, tue, wed, thu, fri, sat, sun = schedule

        # Same-week intake shipped on Wednesday and Friday, excluding rush.
        to_wed = mon[0][6] + tue[0][6]
        to_fri = mon[1][6] + tue[1][6] + wed[0][6] + thu[0][6]

        # Row 4 gives each day's total intake. Track only new pallets here.
        mon_end = mon[4][6]
        tue_end = mon_end + tue[4][6]
        wed_end = tue_end - to_wed + wed[4][6]
        thu_end = wed_end + thu[4][6]
        fri_end = thu_end - to_fri + fri[4][6]
        sat_end = fri_end + sat[4][6]
        sun_end = sat_end + sun[4][6]

        # Three departures clear every opening booking by Friday. The far
        # and middle queues on Sunday determine the near queue by subtraction.
        far = fri[2][6] + sat[2][6] + sun[2][6]
        middle = wed[2][6] + thu[2][6] + fri[1][6] + sat[1][6] + sun[1][6]
        near = sun_end - middle - far

        # Sum all Monday opening states before pricing any of their loads.
        repeat = weeks - 1
        open_first = first + repeat * near
        open_second = second + repeat * middle
        open_third = third + repeat * far
        monday = open_first + weeks * mon[3][6]
        wednesday = open_second + weeks * (to_wed + wed[3][6])
        friday = open_third + weeks * (to_fri + fri[3][6])
        shipped += monday + wednesday + friday
        billed += monday * mon[5][0] + wednesday * wed[5][0] + friday * fri[5][0]

        # Opening bookings spend zero, two or four weekday nights here.
        incoming = mon_end + tue_end + wed_end + thu_end + fri_end
        weekdays = 2*open_second + 4*open_third + weeks * incoming
        weekends = weeks * (sat_end + sun_end)
        nights += weekdays + weekends
        billed += weekdays * mon[5][2] + weekends * sat[5][2]
        first, second, third = near, middle, far

    for day in schedule[:tail]:
        if day[3][0]:
            sent = first + day[3][6]
            shipped += sent
            billed += sent * day[5][0]
            first, second, third = second, third, 0
        first += day[0][6]
        second += day[1][6]
        third += day[2][6]
        waiting = first + second + third
        nights += waiting
        billed += waiting * day[5][2]
    return first, second, third, shipped, nights, billed
