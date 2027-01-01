"""Where does a spring-driven scrollbar settle as a user repeatedly drags it to new positions?"""


def initial(seed):
    return seed % 65536, 0, (seed * 17 + 30011) % 65536, 3 + seed % 29, seed + 1, 0


def step(position, velocity, target, remaining, replay, rebounds):
    if remaining == 0:
        replay = replay * 48271 % 2147483647
        target = replay % 65536
        remaining = 6 + replay // 65536 % 53
    remaining -= 1
    velocity = (27 * velocity + target - position + 16) // 32
    position += velocity
    if position < 0:
        position = 0
        velocity = (0 - velocity) // 2
        rebounds += 1
    elif position > 65535:
        position = 65535
        velocity = (0 - velocity) // 2
        rebounds += 1
    return position, velocity, target, remaining, replay, rebounds


def control(state, ticks):
    x, v, target, remaining, replay, rebounds = state
    while ticks:
        if not remaining:
            replay = replay * 48271 % 2147483647
            delay, target = divmod(replay, 65536)
            remaining = 6 + delay % 53
        run = min(remaining, ticks)
        ticks -= run
        remaining -= run
        bias = target + 16
        for _ in range(run):
            v = (27 * v + bias - x) // 32
            x += v
            if x < 0 or x > 65535:
                x = 0 if x < 0 else 65535
                v = -v // 2
                rebounds += 1
    return x, v, target, remaining, replay, rebounds
