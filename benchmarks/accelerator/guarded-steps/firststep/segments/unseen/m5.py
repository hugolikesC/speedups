"""Track a puck on a short rail with random impulses, drag and damped rebounds."""


def solve(seed, n):
    stream = seed
    position = seed % 1001
    speed = seed % 31 - 15
    hits = 0
    travel = 0
    for i in range(n):
        stream = stream * 16807 % 2147483647
        impulse = stream // 134217728 - 8
        speed = (15 * speed + 4 * impulse) // 16
        travel += -speed if speed < 0 else speed
        position += speed
        if position < 0:
            position = -position
            speed = (-speed) // 2
            hits += 1
        elif position > 1000:
            position = 2000 - position
            speed = (-speed) // 2
            hits += 1
    return position, speed, hits, travel


def control(seed, n):
    x, v = seed % 1001, seed % 31 - 15
    contacts = length = 0
    state = seed
    for _ in range(n):
        state = 16807 * state % 2147483647
        v += (((state >> 27) - 8) * 4 - v) >> 4
        length += abs(v)
        x += v
        if not 0 <= x <= 1000:
            contacts += 1
            x = -x if x < 0 else 2000 - x
            v = -v >> 1
    return x, v, contacts, length
