"""Whole cycles and unfinished tails for four rational slopes."""


def cases():
    # 2x - 3y repeats 3, 2, 1. The last cycle lacks its smallest cube.
    thirds = (17, 8, -1, 12, (0, 0, 0, 0, 0, 0, 8, -36, 54, -27))
    cubes = 5 * (27 + 8 + 1) + 27 + 8

    # In (x+1)(2y-1), the five starting ordinates shift down by seven
    # per cycle. Only the first position survives in the ninth cycle.
    fifths = (41, -21, 4, 15, (-1, -1, 2, 0, 2, 0, 0, 0, 0, 0))
    pairs = sum((5*k + r + 1) * (2*v - 14*k - 1)
                for k in range(8) for r, v in enumerate((0, -2, -3, -4, -6)))
    pairs += 41 * (-113)

    # An intercept one unit below 3s gives y = floor((5x+2)/7).
    # Group x*(5x-7y)^2 by its repeating factor and sum each progression.
    s = 10**14
    sevenths = (10**15, 5*s, 3*s-1, 7*s, (0, 0, 0, 0, 0, 0, 25, -70, 49, 0))
    cycles, tail = divmod(sevenths[0], 7)
    weighted = 0
    for r, v in enumerate((0, -2, 3, 1, -1, 4, 2)):
        count = cycles + (r < tail)
        weighted += v*v * (r*count + 7*count*(count-1)//2)

    # x+y-2 drops by five per eight positions. Expand (v-5k)^3
    # and use the sums of k, k^2 and k^3 for each starting value v.
    eighths = (8*s+3, -13, -3, 8, (-8, 12, 12, -6, -12, -6, 1, 3, 3, 1))
    signed = 0
    for r, v in enumerate((-3, -3, -4, -5, -5, -6, -7, -7)):
        count = s + (r < 3)
        t = count * (count - 1) // 2
        squares = t * (2*count - 1) // 3
        signed += count*v**3 - 15*v*v*t + 75*v*squares - 125*t*t

    return (("thirds", thirds, cubes), ("fifths", fifths, pairs),
            ("sevenths", sevenths, weighted), ("eighths", eighths, signed))
