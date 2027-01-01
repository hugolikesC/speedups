"""Where does a sightseeing walk end and what is its greatest squared distance from the hotel?"""


def solve(seed, n):
    stream = seed
    heading = seed % 4
    east = 0
    north = 0
    farthest = 0
    for i in range(n):
        stream = stream * 16807 % 2147483647
        heading = (heading + stream % 3 - 1) % 4
        blocks = 1 + stream // 5 % 6
        if heading == 0:
            east += blocks
        elif heading == 1:
            north += blocks
        elif heading == 2:
            east -= blocks
        else:
            north -= blocks
        distance = east * east + north * north
        if distance > farthest:
            farthest = distance
    return east, north, farthest


def control(seed, n):
    stream = seed
    direction = seed % 4
    x = y = maximum = 0
    axes = ((1, 0), (0, 1), (-1, 0), (0, -1))
    for _ in range(n):
        stream = stream * 16807 % 2147483647
        direction = (direction + stream % 3 - 1) % 4
        length = stream // 5 % 6 + 1
        dx, dy = axes[direction]
        x += dx * length
        y += dy * length
        squared = x * x + y * y
        if squared > maximum:
            maximum = squared
    return x, y, maximum
