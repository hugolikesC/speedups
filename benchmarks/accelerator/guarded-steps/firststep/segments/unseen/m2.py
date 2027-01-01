"""Budget greenhouse lamp hours and lit days over a seasonal 37-day crop rotation."""


def solve(seed, n):
    date = seed % 365
    age = seed // 365 % 37
    hours = 0
    days = 0
    for i in range(n):
        if date < 80 or date >= 325:
            daylight = 9
        elif date < 150 or date >= 255:
            daylight = 12
        else:
            daylight = 16
        needed = 17 if age < 9 else 14 if age < 26 else 11
        if needed > daylight:
            hours += needed - daylight
            days += 1
        age = 0 if age == 36 else age + 1
        date = 0 if date == 364 else date + 1
    return hours, days


def control(seed, n):
    if n < 37:
        date, age = seed % 365, seed // 365 % 37
        hours = days = 0
        for j in range(n):
            a = (age + j) % 37
            d = (date + j) % 365
            sun = 16 if 150 <= d < 255 else 12 if 80 <= d < 325 else 9
            extra = (17 if a < 9 else 14 if a < 26 else 11) - sun
            if extra > 0:
                hours += extra
                days += 1
        return hours, days
    # Each season has a repeating table of deficits by crop age.
    winter = [8] * 9 + [5] * 17 + [2] * 11
    mild = [5] * 9 + [2] * 17 + [0] * 11
    summer = [1] * 9 + [0] * 28
    rounds, tail = divmod(n, 365 * 37)
    hours = rounds * (120 * sum(winter) + 140 * sum(mild) + 105 * sum(summer))
    days = rounds * (120 * 37 + 140 * 26 + 105 * 9)
    date, age = seed % 365, seed // 365 % 37
    seasons = ((80, winter), (150, mild), (255, summer), (325, mild), (365, winter))
    while tail:
        for end, table in seasons:
            if date >= end:
                continue
            span = min(end - date, tail)
            cycles, rest = divmod(span, 37)
            last = (table + table)[age:age + rest]
            hours += cycles * sum(table) + sum(last)
            days += span - cycles * table.count(0) - last.count(0)
            age = (age + rest) % 37
            date += span
            tail -= span
            if not tail:
                break
        date = 0
    return hours, days
