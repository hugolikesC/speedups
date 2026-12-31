"""Check every prefix by literal simultaneous updates and separate formulas."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    yield state
    for t in range(ticks):
        following = []
        for row in schedule[t % len(schedule)]:
            value = row[-1]
            for i, coefficient in enumerate(row[:-1]):
                value += coefficient * state[i]
            following.append(value)
        state = tuple(following)
        yield state


def wide(x, t):
    scale = 1 << (15 * t)
    return tuple(x[(i + t) % 16] * (-scale if (i + t) // 16 % 2 else scale)
                 for i in range(16))


def gears(x, t):
    result = []
    for start, length in ((0, 4), (4, 5), (9, 7)):
        for pos in range(length):
            turns, rem = divmod(pos + t, length)
            dx = x[start + rem] - (5 * (start + rem) - 31)
            if length == 4 and turns % 2:
                dx = -dx
            result.append(5 * (start + pos) - 31 + dx)
    return tuple(result)


def hidden(x, t):
    # Decode once, index each periodic sequence directly, then re-encode.
    shift = sum(even - odd for even, odd in zip(x[::2], x[1::2]))
    fields = tuple(value - shift for value in x)
    latent = []
    for size in (3, 5, 7):
        block = fields[len(latent):len(latent) + size - 1]
        full = block + (-sum(block),)
        # Every nonconstant ring of prime length has its full period.
        assert len(set(full)) > 1
        latent.extend(full[(t + j) % size] for j in range(size - 1))
    last = fields[-4:]
    assert any(last)  # After four steps this nonzero block changes sign.
    signed = last + tuple(-v for v in last)
    latent.extend(signed[(t + j) % 8] for j in range(4))
    adjustment = sum(even - odd for even, odd in zip(latent[::2], latent[1::2]))
    return tuple(v + adjustment for v in latent)


def funnel(x, t):
    result = []
    for i in range(16):
        links = min(t, max(10 - i, 0))
        if i + t < 10:
            value = x[i + t]
        else:
            turns, slot = divmod(i + t - 10, 6)
            value = x[10 + slot]
            if turns % 2:
                value = 17 - value
        offset = sum((i + j - 4) * (1 << j) for j in range(links))
        result.append((value << links) + offset)
    return tuple(result)


def meter(x, t):
    # Prefix sum of the unrolled belt. Every new lap adds seven per item.
    def prefix(length):
        q, r = divmod(length, 15)
        return q * sum(x[:15]) + 105 * q * (q - 1) // 2 + sum(x[:r]) + 7 * q * r

    belt = tuple(x[(t + j) % 15] + 7 * ((t + j) // 15) for j in range(15))
    reading = x[15] + 2 * prefix(t) - (prefix(t + 6) - prefix(6)) + 3 * t
    return belt + (reading,)


def switches(x, t):
    # The final reflection follows fifteen swaps. With a partial sweep,
    # only the first r+1 positions undergo a left rotation.
    q, r = divmod(t, 16)
    values = x + tuple(53 - v for v in x)
    opening = tuple(values[(i + q) % 32] for i in range(16))
    return opening[1:r + 1] + opening[:1] + opening[r + 1:]


def phase(x, t):
    # A particular day's offset always reaches the same slot after another
    # complete period. Count its occurrences without replaying the updates.
    q, r = divmod(t, 16)
    result = []
    for i in range(16):
        value = x[(i + t) % 16]
        for day in range(16):
            position = (i + t - 1 - day) % 16
            value += (q + int(day < r)) * ((day - 7) * position + 30 - 2 * day)
        result.append(value)
    return tuple(result)


def braid(x, t):
    rounds, remaining = divmod(t, 2)
    top, bottom = [], []
    for i in range(8):
        turns, j = divmod(i + rounds, 8)
        sign = -1 if turns % 2 else 1
        top.append(sign * (x[j] + rounds * x[8 + j]))
        bottom.append(sign * x[8 + j])
    return tuple(bottom + top if remaining else top + bottom)


def validate(item):
    assert type(item) is tuple and len(item) == 4
    label, state, schedule, ticks = item
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert 1 <= len(label) <= 10
    assert type(ticks) is int and 0 <= ticks <= 255
    assert type(state) is tuple and len(state) == 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    norm = 1
    for step in schedule:
        assert type(step) is tuple and len(step) == 16
        for row in step:
            assert type(row) is tuple and len(row) == 17
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            norm = max(norm, sum(map(abs, row)))
    # Include the constant coordinate. The maximum absolute row sum bounds
    # every coefficient and partial dot product through this horizon.
    # Cover the extra square to 256 individual steps as well.
    bound = max(1, *map(abs, state)) * norm**256
    assert bound.bit_length() <= 4096


def main():
    functions = (wide, gears, hidden, funnel, meter, switches, phase, braid)
    formulas = {fn.__name__: fn for fn in functions}
    data = tuple(cases())
    assert len(data) == 8 and data == tuple(cases())
    assert {case[0] for case in data} == set(formulas)
    assert any(len(case[2]) == 16 for case in data)
    verified = 0
    for item in data:
        validate(item)
        label, state, schedule, ticks = item
        formula = formulas[label]
        for t, actual in enumerate(simulate(state, schedule, ticks)):
            assert actual == formula(state, t), (label, t)
            assert all(type(v) is int and v.bit_length() <= 4096 for v in actual)
            if label in ("gears", "hidden") and t:
                assert actual != state
            if label == "phase" and t == 16:
                drift = phase((0,) * 16, t)
                assert actual == tuple(a + b for a, b in zip(state, drift))
                assert actual != state
            verified += 1
        if label == "wide":
            assert max(v.bit_length() for v in actual) == 3845
        if label == "switches":
            assert actual == tuple(53 - v for v in state[:-1]) + state[-1:]
    print(f"Passed all eight schedules and {verified} complete prefix states.")


if __name__ == "__main__":
    main()
