"""How many weekdays pass between two dates as a Gregorian planner advances one day at a time?"""


def initial(seed):
    year = 1600 + seed % 400
    month = 1 + seed // 400 % 12
    day = 1 + seed // 4800 % 28
    # Treat January and February as the last two months of the previous year.
    y = year - 1 if month < 3 else year
    m = month + 12 if month < 3 else month
    weekday = (day + 13 * (m + 1) // 5 + y + y // 4 - y // 100 + y // 400 + 5) % 7
    return year, month, day, weekday, 0


def step(year, month, day, weekday, workdays):
    if weekday < 5:
        workdays += 1
    weekday = (weekday + 1) % 7
    day += 1
    if day > 28:
        limit = 31
        if month == 2:
            limit = 28
            if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0):
                limit = 29
        elif month == 4 or month == 6 or month == 9 or month == 11:
            limit = 30
        if day > limit:
            day = 1
            month += 1
            if month == 13:
                year += 1
                month = 1
    return year, month, day, weekday, workdays


def control(state, ticks):
    from datetime import date

    year, month, day, weekday, workdays = state
    end = date.fromordinal(date(year, month, day).toordinal() + ticks)
    weeks, rest = divmod(ticks, 7)
    first = min(rest, max(0, 5 - weekday))
    following = max(0, weekday + rest - 7)
    return end.year, end.month, end.day, end.weekday(), workdays + weeks * 5 + first + following
