"""Find total grain mass and its first moment along equally spaced weigh stations."""


def solve(data, seed):
    station = seed % 4096
    mass = 0
    moment = 0
    for x in data:
        mass += x
        moment += station * x
        station += 1
    return mass, moment


def control(data, seed):
    from operator import mul
    first = seed & 4095
    return sum(data), sum(map(mul, data, range(first, first + len(data))))
