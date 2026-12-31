"""Independent simulation, analytical answers and matrix product bounds."""

from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases


def simulate(state, schedule, ticks):
    phase = 0
    peak = 0
    for _ in range(ticks):
        output = []
        for row in schedule[phase]:
            total = row[-1]
            for j, old in enumerate(state):
                product = old * row[j]
                total += product
                peak = max(peak, product.bit_length(), total.bit_length())
            output.append(total)
        state = tuple(output)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state, peak


def multiply(left, right):
    columns = tuple(zip(*right))
    result = []
    for row in left:
        values = []
        for column in columns:
            products = tuple(x * y for x, y in zip(row, column))
            # Bound every partial sum in any addition order.
            assert sum(map(abs, products)).bit_length() <= 4096
            values.append(sum(products))
        result.append(tuple(values))
    return tuple(result)


def matrix_result(state, schedule, ticks):
    width = len(state) + 1
    unit = tuple(tuple(int(i == j) for j in range(width)) for i in range(width))
    periods, tail = divmod(ticks, len(schedule))
    block = prefix = unit
    for position, step in enumerate(schedule, 1):
        block = multiply(step + (unit[-1],), block)
        if position == tail:
            prefix = block
    result = unit
    while periods:
        if periods & 1:
            result = multiply(block, result)
        periods >>= 1
        if periods:
            block = multiply(block, block)
    column = tuple((x,) for x in state + (1,))
    final = multiply(multiply(prefix, result), column)
    assert final[-1] == (1,)
    return tuple(entry[0] for entry in final[:-1])


def answers():
    gain = 1_000_000
    m = gain - 1
    # The two-step linear part is identity. Each pair adds (m²+1, -m²-1).
    drift = 127 * (m*m + 1)
    # For the dense shear N, N² vanishes. Only the initial projection
    # and the triangular sum of the projected offsets remain.
    t = 251
    factor = m * (5*t + (2*gain + 3)*t*(t - 1)//2)
    # Thirteen runs of fifteen gains, separated by twelve transfers.
    crest = gain**195
    return {
        "residue": (1, -1),
        "involution": (drift - m*m + 3*m - 3, m*m - m - drift),
        "unwind": (7 - 3*gain + 37, -3),
        "quarter": (-13, 11),
        "dense": (3 + t*gain + factor, -2 - t*gain + factor, 1 + t - factor,
                  7 - t - factor, -5 - 3*t + factor, 11 + 4*t - factor),
        "fan": tuple(8*i - 1 for i in range(16)),
        "crest": (0,) * 12 + (crest, 1 - crest, 12),
        "collapse": (0,) * 13 + (1, 13),
    }


def vector(row, size):
    assert type(row) is tuple and len(row) == size
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def check():
    inputs = tuple(cases())
    assert len(inputs) == 8 and inputs == tuple(cases())
    expected = answers()
    for case in inputs:
        assert type(case) is tuple and len(case) == 4
        label, state, schedule, ticks = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert 1 <= len(label) <= 16
        d = len(state)
        assert 1 <= d <= 16
        vector(state, d)
        assert type(ticks) is int and 0 <= ticks <= 255
        assert type(schedule) is tuple and 1 <= len(schedule) <= 16
        for step in schedule:
            assert type(step) is tuple and len(step) == d
            for row in step:
                vector(row, d + 1)
        actual, peak = simulate(state, schedule, ticks)
        assert actual == expected.pop(label), label
        assert matrix_result(state, schedule, ticks) == actual, label
        assert 64 < peak <= 4096, (label, peak)
        if label == "collapse":
            assert peak == (1_000_000**196).bit_length() == 3907
        print(label, peak)
    assert not expected


if __name__ == "__main__":
    check()
