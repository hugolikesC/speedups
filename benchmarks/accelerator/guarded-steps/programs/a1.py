"""Where will a precision stage finish a constant-jerk motion segment?"""


def initial(seed):
    jerk = 1 + seed % 5
    if seed % 2:
        jerk = -jerk
    return seed % 10001, seed % 211 - 105, (seed // 7) % 25 - 12, jerk


def step(position, speed, acceleration, jerk):
    position += speed
    speed += acceleration
    acceleration += jerk
    return position, speed, acceleration, jerk


def control(state, ticks):
    position, speed, acceleration, jerk = state
    # Repeated discrete integration gives binomial coefficients.
    pairs = ticks * (ticks - 1) // 2
    triples = pairs * (ticks - 2) // 3
    position += ticks * speed + pairs * acceleration + triples * jerk
    speed += ticks * acceleration + pairs * jerk
    return position, speed, acceleration + ticks * jerk, jerk
