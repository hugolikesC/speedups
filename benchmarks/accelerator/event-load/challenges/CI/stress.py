"""Closed-form load histories with simultaneous starts and staggered ends."""


def cases():
    h = 10**15
    m = 10**6

    # Each pair cancels except for its last tick. The survivor alternates sign.
    pulses = []
    for i in range(128):
        w = 900_000 if i % 2 else -900_000
        pulses.append((0, 2 * i + 1, w))
        pulses.append((0, 2 * i + 2, -w))

    # Release one unit every gap ticks after a long constant initial load.
    gap = 2**31 - 1
    start = 9 * gap
    end = h - h % gap
    stairs = tuple((start, end - i * gap, -1) for i in range(513))
    steps = ((-513, end - 512 * gap - start),)
    steps += tuple((level, gap) for level in range(-512, 0))
    steps += ((0, start + h - end),)

    return (
        ("unmask", 16,
         ((2, 10, 7), (2, 13, -7), (2, 6, 3), (2, 2, 99), (2, 16, 0)),
         ((-7, 3), (0, 9), (3, 4))),
        ("relay", 20,
         ((8, 12, -6), (0, 15, 5), (12, 15, 6), (8, 18, -3), (0, 8, -9)),
         ((-4, 12), (-3, 3), (0, 2), (8, 3))),
        ("echo", 31,
         ((4, 21, 5), (4, 28, -6), (4, 15, -3), (4, 21, 5), (4, 11, -1)),
         ((-6, 7), (0, 14), (1, 4), (4, 6))),
        ("packed", 7,
         ((0, 7, -1),) * 97 + ((0, 6, 1),) * 95 + ((0, 5, 1),),
         ((-97, 1), (-2, 1), (-1, 5))),
        ("pulses", 256,
         tuple(reversed(pulses)),
         ((-900_000, 64), (0, 128), (900_000, 64))),
        ("stairs", h,
         stairs[1::2] + stairs[::2],
         steps),
        ("lasttick", h,
         ((h // 2, h, -m), (h // 2, h - 2, m),
          (h // 2, h - 1, m), (h // 2, h - 3, -m)),
         ((-m, 1), (0, h - 2), (m, 1))),
        ("wide", h,
         ((23, h - 1, -m),) * 2200 + ((23, h // 2, m), (23, h, 7)),
         ((7 - 2200 * m, h // 2 - 1), (7 - 2199 * m, h // 2 - 23),
          (0, 23), (7, 1))),
    )
