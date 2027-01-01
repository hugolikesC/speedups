"""Single-process boundary for the trusted local study. Run through measure.py."""
import sys

sys.path[:0] = [sys.argv[1], sys.argv[2]]
program = __import__(sys.argv[3])
state = program.initial(int(sys.argv[4]))
n = int(sys.argv[5])
method = sys.argv[6]


def ordinary(step, start, ticks):
    for _ in range(ticks):
        start = step(*start)
    return start


if method == "ordinary":
    result = ordinary(program.step, state, n)
elif method == "specialist":
    result = program.control(state, n)
elif method == "candidate":
    from skip import run_steps
    result = run_steps(program.step, state, n)
else:
    raise ValueError(method)
print(result)
