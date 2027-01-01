"""Sum squared daily changes for temperatures in tenths of a degree Celsius.

Divide the integer score by 100 to obtain the sum in squared degrees Celsius.
Keep the preceding reading in a local variable while advancing one iterator.
This avoids building a pair for every day and uses constant extra space.
The initial default is unused when there are no readings.
"""


def total(temperatures):
    readings = iter(temperatures)
    previous = next(readings, 0)
    score = 0
    for current in readings:
        change = current - previous
        score += change * change
        previous = current
    return score
