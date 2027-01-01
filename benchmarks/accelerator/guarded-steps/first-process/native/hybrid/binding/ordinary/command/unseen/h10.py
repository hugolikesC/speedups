"""How well does a camera pan head track changing subjects with a speed limit and mechanical stops?"""


def solve(seed, n):
    stream = seed
    position = seed % 3001
    velocity = 0
    target = position
    saturated = 0
    squared = 0
    for frame in range(n):
        if frame % 17 == 0:
            stream = stream * 48271 % 2147483647
            target = stream % 3001
        velocity += (target - position) // 12 - velocity // 4
        if velocity > 96:
            velocity = 96
            saturated += 1
        elif velocity < -96:
            velocity = -96
            saturated += 1
        position += velocity
        if position < 0:
            position = 0
            velocity = 0
        elif position > 3000:
            position = 3000
            velocity = 0
        error = position - target
        squared += error * error
    return position, velocity, saturated, squared


def control(seed, n):
    stream = seed
    pos = seed % 3001
    speed = limited = error_sum = 0
    for first in range(0, n, 17):
        stream = stream * 48271 % 2147483647
        goal = stream % 3001
        for _ in range(min(n - first, 17)):
            speed = (3 * speed + 3) // 4 + (goal - pos) // 12
            if speed > 96:
                speed = 96
                limited += 1
            elif speed < -96:
                speed = -96
                limited += 1
            pos += speed
            if pos < 0:
                pos = speed = 0
            elif pos > 3000:
                pos, speed = 3000, 0
            distance = goal - pos
            error_sum += distance * distance
    return pos, speed, limited, error_sum
