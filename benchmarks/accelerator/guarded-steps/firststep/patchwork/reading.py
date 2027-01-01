"""Return the final value and cumulative total of a byte-driven sensor."""
def reading(data, seed):
    level = seed
    area = 0
    for change in data:
        level += change
        area += level
    return level, area
