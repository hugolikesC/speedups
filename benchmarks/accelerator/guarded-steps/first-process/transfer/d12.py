"""How far does a retrieval lift travel serving two pick lists while reversing only when nothing lies ahead?"""


def initial(seed):
    floor = seed % 40
    direction = 1 if seed % 3 == 0 else 0 - 1
    a = seed // 11 % 40
    b = seed // 47 % 40
    return floor, direction, a, b, 0, seed + 1, 0, 0, 0


def step(floor, direction, a, b, dwell, source, picks, travel, reversals):
    if dwell > 0:
        dwell -= 1
    elif floor == a or floor == b:
        if floor == a:
            source = 48271 * source % 2147483647
            a = (floor + 1 + source % 39) % 40
            picks += 1
        if floor == b:
            source = 48271 * source % 2147483647
            b = (floor + 1 + source % 39) % 40
            picks += 1
        dwell = 2
    else:
        if direction > 0 and a < floor and b < floor:
            direction = 0 - 1
            reversals += 1
        elif direction < 0 and a > floor and b > floor:
            direction = 1
            reversals += 1
        floor += direction
        travel += 1
    return floor, direction, a, b, dwell, source, picks, travel, reversals


def control(state, ticks):
    floor, direction, a, b, dwell, source, picks, travel, reversals = state
    while ticks:
        if dwell:
            pause = min(dwell, ticks)
            ticks -= pause
            dwell -= pause
            continue
        da = (a - floor) * direction
        db = (b - floor) * direction
        if not da or not db:
            if not da:
                source = source * 48271 % 2147483647
                a = (a + source % 39 + 1) % 40
                picks += 1
            if not db:
                source = source * 48271 % 2147483647
                b = (b + source % 39 + 1) % 40
                picks += 1
            dwell = 2
            ticks -= 1
            continue
        if da < 0 and db < 0:
            da, db = -da, -db
            direction = -direction
            reversals += 1
        distance = min(da, db) if da > 0 and db > 0 else max(da, db)
        run = min(ticks, distance)
        floor += direction * run
        travel += run
        ticks -= run
    return floor, direction, a, b, dwell, source, picks, travel, reversals
