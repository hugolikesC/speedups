"""Check support, integer growth and exact answers without a solver."""

from itertools import cycle, islice
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    for step in islice(cycle(schedule), ticks):
        new = []
        for row in step:
            x = row[-1]
            for j, old in enumerate(state):
                x += row[j] * old
            new.append(x)
        state = tuple(new)
    return state


def combine(first, second):
    # Include the homogeneous coordinate to propagate first-step offsets.
    columns = tuple(zip(*(first + ((0,) * len(first) + (1,),))))
    return tuple(tuple(sum(a*b for a, b in zip(row, col)) for col in columns)
                 for row in second)


def frozen_support(first, second, combined):
    # Intentionally wrong. Keep both original rows' occupied columns but
    # discard all newly reached columns, preserving the correct offset.
    rows = []
    for a, b, c in zip(first, second, combined):
        kept = tuple(x if a[j] or b[j] else 0 for j, x in enumerate(c[:-1]))
        rows.append(kept + c[-1:])
    return tuple(rows)


def check_fields(fields, size):
    assert type(fields) is tuple and len(fields) == size
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in fields)


def check_input(state, schedule, ticks):
    d = len(state)
    assert 1 <= d <= 16
    check_fields(state, d)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 2 <= ticks <= 255
    norm = 1
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            check_fields(row, d + 1)
            assert 1 <= sum(x != 0 for x in row[:-1]) <= d // 2
            norm = max(norm, sum(map(abs, row)))
    # The augmented maximum row sum bounds every composition, even if an
    # implementation squares up to the next power of two in individual ticks.
    horizon = 1 << (ticks - 1).bit_length()
    bound = max(1, *map(abs, state)) * norm**horizon
    assert bound.bit_length() <= 4096


def verify_case(state, schedule, ticks):
    check_input(state, schedule, ticks)
    d = len(state)
    program = schedule * 2 if len(schedule) & 1 else schedule
    pairs = tuple(combine(a, b) for a, b in zip(program[::2], program[1::2]))
    dense = pairs[0]
    assert all(all(row[:-1]) for pair in pairs for row in pair)
    # A change of one input by one must affect every output after two ticks.
    baseline = simulate(state, schedule, 2)
    for j in range(d):
        changed = state[:j] + (state[j] + 1,) + state[j+1:]
        after = simulate(changed, schedule, 2)
        assert tuple(x - y for x, y in zip(after, baseline)) == tuple(row[j] for row in dense)

    def paired_answer(transitions):
        result = simulate(state, transitions, ticks // 2)
        if ticks & 1:
            last = schedule[(ticks - 1) % len(schedule)]
            result = simulate(result, (last,), 1)
        return result

    answer = simulate(state, schedule, ticks)
    assert all(type(x) is int for x in answer)
    assert paired_answer(pairs) == answer
    frozen = tuple(frozen_support(a, b, c)
                   for a, b, c in zip(program[::2], program[1::2], pairs))
    assert paired_answer(frozen) != answer
    return answer, dense


def main():
    jobs = tuple(cases())
    assert jobs == tuple(cases()) and len(jobs) == 8
    answers = {}
    for job in jobs:
        assert type(job) is tuple and len(job) == 4
        label, state, schedule, ticks = job
        assert type(label) is str and 1 <= len(label) <= 16
        assert label.isascii() and label.isalpha() and label.islower() and label not in answers
        answers[label], dense = verify_case(state, schedule, ticks)
        if label == "overlap":
            assert dense[0] == (3, -6, 1, 4, -1, -2, 1, -6)
        if label == "uneven":
            assert dense != combine(schedule[1], schedule[0])
        if label == "echo":
            period = combine(dense, combine(schedule[2], schedule[3]))
            assert period == tuple(tuple(6 * int(i == j) for j in range(5)) for i in range(4))
        if label == "nilpotent":
            assert all(not any(row[:-1]) for row in combine(dense, dense))
    # The two small jobs have hand-calculated intermediate states
    # (2, 4, 6, 2) and (9, -17, 2, 11) then (48, 29, 0, -5).
    assert answers["butterfly"] == (8, 6, -4, 2)
    assert answers["square"] == (-5, -17, 124, 9)
    # A squared gives 3I. B squared gives 2I. The final three commands
    # in echo therefore apply 2A after 32 full multiplications by 6.
    assert answers["echo"] == tuple(2 * 6**32 * v for v in (-4, 5, 19, -2))
    # The dense row sums to zero. Its dot product with the bias is 93.
    assert answers["nilpotent"] == tuple(k*k + 81 for k in range(1, 10))
    print("Passed eight paired answers, eight stale-mask rejections and four independent results.")


if __name__ == "__main__":
    main()
