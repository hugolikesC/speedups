"""Compare the literal loops, a general interpreter and a running press clock."""

import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def tiny_total(bounds, expr):
    operations = {'+': operator.add, '-': operator.sub, '*': operator.mul}

    def value(node, positions):
        if type(node) is int:
            return node
        if node[0] == 'var':
            return positions[node[1]]
        op, left, right = node
        return operations[op](value(left, positions), value(right, positions))

    def visit(positions):
        if len(positions) == len(bounds):
            return value(expr, positions)
        row = bounds[len(positions)]
        stop = row[0] + sum(a * x for a, x in zip(row[1:], positions))
        assert 0 <= stop <= 8
        return sum(visit(positions + (i,)) for i in range(stop))

    return visit(())


def inspect_schedule(bounds, expr, size):
    assert type(bounds) is tuple and bounds == ((size,), (0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
    op, cards, seconds = expr
    assert type(expr) is tuple and op == '*'
    for index, term in enumerate((cards, seconds)):
        assert type(term) is tuple and len(term) == 3 and term[0] == '+'
        assert type(term[2]) is tuple and len(term[2]) == 3 and term[2][0] == '*'
        assert type(term[2][2]) is tuple and term[2][2] == ('var', index)
        assert type(term[2][2][1]) is int
        assert all(type(v) is int and 0 < v <= 10**6 for v in (term[1], term[2][1]))

    # Recover the physical inputs and verify both durations use the same rate.
    first = cards[1] // 4
    step = cards[2][1] // 4
    assert 5 <= first <= 25 and first * 4 == cards[1]
    assert 1 <= step <= 5 and step * 4 == cards[2][1]
    rate = seconds[2][1] // step
    assert 1 <= rate <= 3 and rate * step == seconds[2][1]
    setup = seconds[1] - rate * first
    assert setup in (10, 20, 30, 40)
    return first, step, rate, setup


def check_small(bounds, expr, size):
    assert 0 <= size <= 8
    first, step, rate, setup = inspect_schedule(bounds, expr, size)
    elapsed = waiting = 0
    sheets = first
    for _ in range(size):
        waiting += 4 * sheets * elapsed
        elapsed += setup + rate * sheets
        sheets += step
    answer = direct(bounds, expr)
    assert type(answer) is int and answer == waiting == tiny_total(bounds, expr)
    return answer


def main():
    # Three batches of 20, 40 and 60 cards wait 0, 20 and 50 seconds.
    manual = ('*', ('+', 20, ('*', 20, ('var', 0))),
              ('+', 20, ('*', 10, ('var', 1))))
    assert check_small(((3,), (0, 1)), manual, 3) == 3800

    schedules = []
    for seed in range(24):
        base, template = generate(seed, 0)
        schedules.append(inspect_schedule(base, template, 0))
        for size in range(9):
            case = generate(seed, size)
            assert type(case) is tuple and case == generate(seed, size)
            bounds, expr = case
            assert expr == template
            check_small(bounds, expr, size)
    assert all(min(column) < max(column) for column in zip(*schedules))

    large = generate(23, 10**12)
    assert large == (((10**12,), (0, 1)), generate(23, 0)[1])
    inspect_schedule(*large, 10**12)
    print('Passed 216 generated cases, one hand calculation and one large input shape')


if __name__ == '__main__':
    main()
