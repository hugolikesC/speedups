"""Try the installed accelerator against an existing implementation.

Run with python3 -m examples.payback --cycles 500 from the repository,
or download this file and run python3 payback.py --cycles 500 after installation.
"""
import argparse
from dataclasses import dataclass
from statistics import median_low, median_high
from time import perf_counter_ns
from unicodedata import normalize


@dataclass(frozen=True)
class Comparison:
    """Time one complete mix. Store twice the medians to retain half nanoseconds."""

    setup_ns: int
    check_ns: int
    direct_twice_ns: tuple
    planned_twice_ns: tuple

    @property
    def first_win(self):
        """First positive cycle with a strict saving including the whole trial."""
        gain = sum(self.direct_twice_ns) - sum(self.planned_twice_ns)
        if gain <= 0:
            return None
        return 2 * (self.setup_ns + self.check_ns) // gain + 1

    def choose(self, direct, plan, cycles):
        if type(cycles) is not int or cycles < 1:
            raise ValueError("use a positive integer cycle count")
        first = self.first_win
        return plan if first is not None and cycles >= first else direct


def compare(direct, prepare, jobs, check, *, clock=perf_counter_ns):
    """Return a trained plan and the costs of trying it on separate validation jobs.

    Supply independent, repeatable jobs and functions without side effects.
    check(expected, actual) must raise on any difference, including type errors.
    """
    start = clock()
    plan = prepare()
    ready = clock()
    totals = ([], [])
    methods = (direct, plan)
    for job in jobs:
        expected = direct(job)
        check(expected, plan(job))
        times = ([], [])
        # Each call goes first four times and second four times.
        for i in range(8):
            for slot in (i % 2, 1 - i % 2):
                run = methods[slot]
                before = clock()
                result = run(job)
                elapsed = clock() - before
                check(expected, result)
                times[slot].append(elapsed)
                del result
        for ns, group in zip(times, totals):
            group.append(median_low(ns) + median_high(ns))
    if not totals[0]:
        raise ValueError("supply at least one validation job")
    done = clock()
    return plan, Comparison(ready - start, done - ready, *map(tuple, totals))


# Example application. Each job is a tuple of batches of product labels.
def clean(label):
    return " ".join(normalize("NFKC", label).casefold().split())


def original(job):
    return tuple(tuple(map(clean, batch)) for batch in job)


def check_labels(expected, result):
    if (type(result) is not tuple or
            any(type(row) is not tuple or any(type(x) is not str for x in row)
                for row in result) or result != expected):
        raise AssertionError("label outputs differ")


def inputs(offset, width, distinct):
    return tuple(tuple(f"  CAFE\u0301   Item {(j + i + offset) % distinct:04d}  "
                       for j in range(width)) for i in range(4))


def prepare():
    from speedups.accelerator import Accelerator

    stream = Accelerator().map(clean).streams(baseline=original)
    train = (inputs(1, 20, 73), inputs(2, 36, 91),
             inputs(3, 512, 12), inputs(4, 800, 32))
    return stream.tune(train, group=lambda job: len(job[0]) >= 256 if job else False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycles", type=int, default=500, help="future repetitions of the two jobs")
    args = parser.parse_args(argv)
    if args.cycles < 1:
        parser.error("--cycles must be positive")
    jobs = inputs(5, 32, 113), inputs(6, 704, 21)
    plan, cost = compare(original, prepare, jobs, check_labels)
    run = cost.choose(original, plan, args.cycles)
    for i, (direct, planned) in enumerate(zip(cost.direct_twice_ns, cost.planned_twice_ns)):
        print(f"Job {i+1} ({plan.name_for(jobs[i])})   "
              f"direct {direct/2000:.2f} us   planned {planned/2000:.2f} us")
    print(f"Setup {cost.setup_ns/1e6:.3f} ms   validation {cost.check_ns/1e6:.3f} ms")
    print("Projected first saving in two-job cycles", cost.first_win or "never")
    unit = "cycle" if args.cycles == 1 else "cycles"
    choice = "the original function" if run is original else "the plan"
    print(f"For {args.cycles} future {unit} use {choice}")
    # Evaluate a third size once. The projected number of cycles is never executed.
    new = inputs(7, 640, 19)
    check_labels(original(new), run(new))
    print("New job matched. Timings and the recommendation depend on this machine and mix.")


if __name__ == "__main__":
    main()
