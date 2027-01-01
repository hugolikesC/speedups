"""Sum squared readings from a simulated pump's cumulative volume meter.

At tick zero the meter reads an initial volume in microlitres. Each tick
adds a fixed dose, even between recorded samples. This block contributes
its sum of squares in squared microlitres to the numerator of the second
raw moment. Averaging takes place after all blocks have been combined.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    start = rng.randrange(5)
    stride = rng.randint(1, 3)
    initial = rng.randint(1, 5)
    dose = rng.randint(1, 5)
    if distant:
        start += 10**10
    stop = start + n * stride
    return start, stop, stride, initial, dose


def total(start, stop, stride, initial, dose):
    return sum((initial + tick * dose) ** 2 for tick in range(start, stop, stride))


def check(start, stop, stride, initial, dose):
    """Advance the squared readings by their first and second differences."""
    reading = initial + start * dose
    rise = stride * dose
    square = reading * reading
    # The change from r squared to (r + rise) squared grows by 2 * rise squared.
    change = (2 * reading + rise) * rise
    second = 2 * rise * rise
    result = 0
    samples = (stop - start + stride - 1) // stride
    for _ in range(samples):
        result += square
        square += change
        change += second
    return result
