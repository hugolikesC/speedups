"""Measure the energy of an unsigned audio buffer relative to a calibrated silence level."""


def solve(data, seed):
    center = 96 + seed % 65
    energy = 0
    for x in data:
        deviation = x - center
        energy += deviation * deviation
    return energy


def control(data, seed):
    center = 96 + seed % 65
    if len(data) < 256:
        return sum((v - center) ** 2 for v in data)
    # Split the squared amplitudes across two byte lookup tables.
    values = [(v - center) ** 2 for v in range(256)]
    low = bytes(t % 256 for t in values)
    high = bytes(t // 256 for t in values)
    return sum(data.translate(low)) + 256 * sum(data.translate(high))
