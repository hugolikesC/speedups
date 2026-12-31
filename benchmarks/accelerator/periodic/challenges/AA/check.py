"""Check exact signed recurrences against independent calculations."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    cursor = 0
    for _ in range(ticks):
        result = []
        for row in schedule[cursor]:
            value = row[-1]
            for j in range(len(state)):
                value += row[j] * state[j]
            result.append(value)
        state = tuple(result)
        cursor += 1
        if cursor == len(schedule):
            cursor = 0
    return state


def answers():
    power = (-32768) ** 255
    return {
        # Odd reflection about the midpoint of 0 and 13.
        "mirror": (21,),
        # Each pair subtracts 19. Only the first reflection follows.
        "glide": (7 - (-23 - 126 * 19),),
        # Squaring fixes x and subtracts twice x from y.
        "skew": (-7, 5 + 127 * 14),
        # About (2, -3, 7), three steps negate and six restore.
        # Step 250 reflects the first result (0, 1, 6) in that center.
        "twist": (4, -7, 8),
        # Each four steps add two to z. The last two subtract one.
        "mixed": (9, -4, -31 + 60 * 2 - 1),
        # The linear part squares to identity. The pair translates by
        # (40, 24, 44), while the first result is (27, 27, 42).
        "dense": (27 + 98 * 40, 27 + 98 * 24, 42 + 98 * 44),
        # The last field cycles through 13, -3, -1, 4, 6, -10.
        # At tick 124 the other fields are its four signed delays.
        "late": (13, 3, -1, -4, 6),
        # The second field accumulates a signed geometric progression.
        "wide": (524288 * power, -7 + 524288 * ((1 - power) // 32769)),
    }


def vector(values, size):
    assert type(values) is tuple and len(values) == size
    assert all(type(x) is int and abs(x) <= 1000000 for x in values)


def main():
    records = tuple(cases())
    assert len(records) == 8 and records == tuple(cases())
    expected = answers()
    seen = set()
    for record in records:
        assert type(record) is tuple and len(record) == 4
        name, state, schedule, ticks = record
        assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
        assert name not in seen and len(name) <= 12
        seen.add(name)
        assert type(ticks) is int and 0 <= ticks <= 255
        d = len(state)
        assert 1 <= d <= 16
        vector(state, d)
        assert type(schedule) is tuple and 1 <= len(schedule) <= 16
        norm = 1
        for step in schedule:
            assert type(step) is tuple and len(step) == d
            for row in step:
                vector(row, d + 1)
                norm = max(norm, sum(map(abs, row)))

        # The homogeneous last row has sum one. The maximum absolute row
        # sum bounds every product through this horizon and its partial sums.
        bound = max(1, *map(abs, state)) * norm**ticks
        assert bound.bit_length() <= 4096
        result = simulate(state, schedule, ticks)
        assert result == expected[name], (name, result)
        assert all(type(x) is int and abs(x) <= bound for x in result)
    assert seen == expected.keys()


if __name__ == "__main__":
    main()
