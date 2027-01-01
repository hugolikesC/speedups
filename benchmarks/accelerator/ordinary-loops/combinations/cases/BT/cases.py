"""Compare ink charges for decimal serials and closely related labels.

The ordinary batch includes its first number and excludes first + n. Zero
prints once. A minus sign fails integer conversion unless explicitly removed.
Padding, cropping and offsets can all change the bill at a power of ten.
"""


def ink(first, n, prices):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number))


def credit(n, prices, *, first=0):
    return sum(prices[int(digit)] for number in range(first, n + first)
               for digit in str(number))


def padded(first, n, prices, width):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number).zfill(width))


def last_columns(first, n, prices, width):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number)[-width:])


def magnitude(first, n, prices):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(abs(number)))


def shifted(first, n, prices, offset):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number + offset))


def zero_last(first, n, prices):
    return sum(prices[int(digit) - 1] for number in range(first, first + n)
               for digit in str(number))


def inclusive(first, n, prices):
    return sum(prices[int(digit)] for number in range(first, first + n + 1)
               for digit in str(number))


def until(first, stop, prices):
    return sum(prices[int(digit)] for number in range(first, stop)
               for digit in str(number))


def backwards(first, n, prices):
    return sum(prices[int(digit)] for number in range(first, first - n, -1)
               for digit in str(number))


def cases():
    prices = [11, 2, 5, 7, 3, 17, 19, 13, 23, 29]
    rebates = [-5, 2, 0, -3, 7, -11, 1, 13, 4, -9]
    zeros = [1] + [0] * 9
    return (
        (ink, (0, 1, prices), {}),
        (ink, (0, 385, zeros), {}),
        (ink, (999998, 386, rebates), {}),
        (credit, (402, rebates), {"first": 99}),
        (credit, (391, zeros), {"first": 99999997}),
        (ink, (-2, 0, None), {}),
        (ink, (500, -8, prices), {}),
        (ink, (-1, 386, prices), {}),
        (ink, (9, 385, prices[:-1]), {}),
        (ink, (0, 385, [0.25] + [0] * 9), {}),
        (credit, (386.0, prices), {}),
        (padded, (98, 395, prices, 5), {}),
        (last_columns, (98, 395, prices, 2), {}),
        (magnitude, (-200, 401, prices), {}),
        (shifted, (99, 390, prices, 1), {}),
        (shifted, (0, 395, prices, -1), {}),
        (zero_last, (0, 411, prices), {}),
        (inclusive, (615, 385, zeros), {}),
        (inclusive, (0, 0, prices), {}),
        (until, (90, 501, prices), {}),
        (backwards, (399, 400, prices), {}),
        (backwards, (391, 393, prices), {}),
    )
