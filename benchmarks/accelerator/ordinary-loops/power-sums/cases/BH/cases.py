"""Compare equivalent power spellings and the evaluation of range steps.

The same integer charge can use repeated small powers, a high literal
power or an exponent supplied by the caller. A power in the step instead
controls which positions are visited and can fail before the first visit.
"""


def factored(start, stop, center):
    return sum((((i - center)**3)**2)**2 for i in range(start, stop))


def twelfth(start, stop, center):
    return sum((i - center)**12 for i in range(start, stop))


def thirteenth(start, stop, center):
    return sum((i - center)**13 for i in range(start, stop))


def selected(start, stop, center, exponent):
    return sum((i - center)**exponent for i in range(start, stop))


def differences(start, stop):
    total = 0
    for i in range(start, stop):
        total += (i + 1)**14 - i**14
    return total


def plain_step(start, stop, step):
    return sum(i**3 for i in range(start, stop, step))


def constant_step(start, stop):
    return sum(i**3 for i in range(start, stop, 2**4))


def squared_step(start, stop, base):
    return sum(i**3 for i in range(start, stop, base**2))


def selected_step(start, stop, base, exponent):
    return sum(i**3 for i in range(start, stop, base**exponent))


def cases():
    center = 999_999_999_999_000
    symmetric = (center - 192, center + 193, center)
    extended = (center - 192, center + 194, center)
    return [
        # All three twelfth powers visit the same 385 positions.
        (factored, symmetric, {}),
        (twelfth, symmetric, {}),
        (selected, symmetric, {"exponent": 12}),
        (twelfth, (center - 192, center + 192, center), {}),
        # Odd powers cancel in pairs until one extra endpoint enters.
        (thirteenth, symmetric, {}),
        (thirteenth, extended, {}),
        (selected, extended + (13,), {}),
        (selected, symmetric + (0,), {}),  # Includes 0**0.
        (selected, (center, center + 385, 0, 2), {}),
        # Adjacent powers telescope, even across zero.
        (differences, (-192, 192), {}),
        (differences, (center, center + 385), {}),
        # Four ways to step by 16. The small shift prevents cancellation.
        (plain_step, (-3071, 3074, 16), {}),
        (constant_step, (-3071, 3074), {}),
        (squared_step, (-3071, 3074, -4), {}),
        (selected_step, (-3071, 3074, 2), {"exponent": 4}),
        (selected_step, (1544, -1537, -2, 3), {}),
        (selected_step, (-191, 194, 0, 0), {}),
        (selected_step, (7, 400, center, 14), {}),
        # Even with equal endpoints, Python evaluates and validates the step.
        (squared_step, (4, 4, 0), {}),
        (selected_step, (4, 4, 0, -1), {}),
    ]
