"""Count leap years and 53-week ISO years from a Gregorian start year."""


def solve(seed, n):
    year = (seed - 1) % 400 + 1
    past = year - 1
    weekday = (past + past // 4 - past // 100) % 7
    leaps = 0
    extra = 0
    for i in range(n):
        leap = 0
        if year % 4 == 0 and (year % 100 != 0 or year == 400):
            leap = 1
            leaps += 1
        if weekday == 3 or weekday == 2 and leap == 1:
            extra += 1
        weekday = (weekday + 1 + leap) % 7
        year += 1
        if year == 401:
            year = 1
    return leaps, extra


def control(seed, n):
    before = seed - 1
    after = before + n
    left = before // 4 - before // 100 + before // 400
    right = after // 4 - after // 100 + after // 400
    # The first ISO week is always the one containing January 4.
    start = (365 * before + left + 3) // 7
    finish = (365 * after + right + 3) // 7
    return right - left, finish - start - 52 * n
