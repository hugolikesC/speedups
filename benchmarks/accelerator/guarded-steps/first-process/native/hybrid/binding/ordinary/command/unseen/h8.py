"""What signed double area and travel distance does a repeating plotter trace accumulate before closure?"""


def solve(seed, n):
    home_x = seed % 43
    home_y = seed // 43 % 47
    x = home_x
    y = home_y
    cross = 0
    travel = 0
    for move in range(n):
        next_x = (x + 17) % 43
        next_y = (y + 19) % 47
        cross += x * next_y - y * next_x
        travel += next_x - x if next_x > x else x - next_x
        travel += next_y - y if next_y > y else y - next_y
        x = next_x
        y = next_y
    return cross + x * home_y - y * home_x, travel


def control(seed, n):
    sx = seed % 43
    sy = seed // 43 % 47
    wraps = (sx + 17 * n) // 43 + (sy + 19 * n) // 47
    travel = 36 * n + 9 * wraps
    # A full period visits every coordinate pair. Each signed increment
    # of one axis then contributes against every coordinate of the other.
    x, y = sx, sy
    area = 0
    for _ in range(n % 2021):
        dx = 17 if x < 26 else -26
        dy = 19 if y < 28 else -28
        area += x * dy - y * dx
        x += dx
        y += dy
    return area + x * sy - y * sx, travel
