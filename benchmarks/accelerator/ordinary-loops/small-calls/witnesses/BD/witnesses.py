"""Count meter readings and sum their timestamps for an exact mean time.

Times are integer milliseconds from a common origin. Sampling starts at
the first timestamp, repeats every stride milliseconds, and excludes stop.
The timestamp sum is the numerator before dividing by the reading count.
"""


def reading_count(first, stop, stride):
    return sum(1 for tick in range(first, stop, stride))


def timestamp_sum(first, stop, stride):
    total = 0
    for tick in range(first, stop, stride):
        total += tick
    return total


def witnesses():
    schedules = (
        (734_591_000_002, 735_588_000_002, 997),
        (291_435_800_017_091, 934_665_900_228_614, 125),
        (37, 999_999_999_999_998, 3),
        (84_029, 803_140_512_876_249, 1),
    )
    rows = []
    for first, stop, stride in schedules:
        # Back up from the last permitted millisecond to the sampling grid.
        last = stop - 1 - (stop - 1 - first) % stride
        count = (last - first) // stride + 1
        # Pairing the sequence with its reverse doubles the desired sum.
        ticks = count * (first + last) // 2
        args = first, stop, stride
        rows.append((reading_count, args, {}, count))
        rows.append((timestamp_sum, args, {}, ticks))
    return rows
