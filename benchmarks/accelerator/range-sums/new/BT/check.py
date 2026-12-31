"""Verify the workload using a general recursive evaluator on small inputs."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(node, prefix):
    if type(node) is int:
        return node
    if node[0] == "var":
        return prefix[node[1]]
    op, a, b = node
    left = evaluate(a, prefix)
    right = evaluate(b, prefix)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def exhaustive(bounds, expr):
    def walk(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(a * x for a, x in zip(row[1:], prefix))
        return sum(walk(prefix + (k,)) for k in range(stop))

    return walk(())


def measure(node):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 0, set()
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 3
        return 1, 1, 1, {node[1]}
    op, a, b = node
    assert op in ("+", "-", "*")
    n, x, i, left = measure(a)
    m, y, j, right = measure(b)
    return n + m + 1, max(x, y) + 1, i + j if op == "*" else max(i, j), left | right


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (n, 0), (1, 1, 0))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
    nodes, depth, degree, used = measure(expr)
    assert nodes <= 63 and depth <= 24 and degree == 2 and used == {0, 1, 2}


def main():
    # A 40 by 25 label, a 2 mm gap and 200 square mm per varnish mark.
    # One column gives two proofs. Two columns give two choices per height.
    hand = (1200, 2480, 2250, 2450, 4664, 5064)
    job = generate(0, 2)
    assert direct(*job) == exhaustive(*job) == sum(hand) == 18108
    assert direct(*generate(0, 0)) == 0
    assert direct(*generate(0, 1)) == 1200

    profiles = set()
    for seed in (*range(-12, 12), 10**50 + 5, -(10**41)):
        sample = generate(seed, 0)[1]
        profiles.add(sample)
        for n in range(9):
            job = generate(seed, n)
            validate(job, n)
            assert job == generate(seed, n) and job[1] == sample
            answer = direct(*job)
            assert type(answer) is int and answer == exhaustive(*job)
    assert len(profiles) == 24

    large = generate(11, 10**12)
    validate(large, 10**12)
    assert large[1] == generate(11, 1)[1]


if __name__ == "__main__":
    main()
