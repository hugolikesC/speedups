"""A small fee gives no bound on the number of samples billed.

A survey line spans signed millimetre coordinates. Including the far end
adds one sample to the usual 384. Folded unit conversions and repeated
passes also hide work. A large serial number can mean very few labels.
"""


def survey_line(price, step=1_000_000):
    cost = 0
    for position in range(-192_000_000, 192_000_000, step):
        cost += price
    return cost


def both_endpoints(price):
    return sum(price for position in range(-192_000_000, 192_000_001, +1_000_000))


def half_kilometres(price):
    # Express the endpoints in kilometres and convert to millimetres.
    cost = 0
    for position in range(-(128 * 10**6), 128 * 10**6 + 1, +(500 * 1000)):
        cost += price
    return cost


def repeated_passes(passes, *, price=2):
    cost = 0
    for position in range(-8_000_000, +8_000_000, +1_000_000):
        for visit in range(passes):
            cost += price
    return cost


def sample_labels(stop, price):
    return sum(price for serial in range(9_000_000_000, stop, +1))


def cases():
    return [
        (survey_line, (3,), {}),
        (survey_line, (1, 1_003_000), {}),
        (survey_line, (), {"price": 2, "step": 999_999}),
        (survey_line, (None, -1), {}),
        (survey_line, (2, 0), {}),
        (survey_line, (2, 1_000_000.0), {}),
        (both_endpoints, (1,), {}),
        (both_endpoints, (True,), {}),
        (both_endpoints, (None,), {}),
        (half_kilometres, (-2,), {}),
        (half_kilometres, (), {"price": 0}),
        (repeated_passes, (23,), {"price": 3}),
        (repeated_passes, (24,), {}),
        (repeated_passes, (25,), {"price": 1}),
        (repeated_passes, (24, 1), {}),
        (sample_labels, (9_000_000_000, None), {}),
        (sample_labels, (9_000_000_001, 3), {}),
        (sample_labels, (9_000_000_383, 4), {}),
        (sample_labels, (9_000_000_384, 5), {}),
        (sample_labels, (9_000_000_385, 6), {}),
    ]
