"""Check reverse planning with a separate small instruction interpreter."""

from itertools import product
from pathlib import Path
import sys


# Three simultaneous destinations. Each cell gives a read mask. A negative
# entry leaves the destination alone. Zero writes a constant.
OPS = (
    (-1, -1, -1), (0, -1, -1), (-1, 1, -1), (2, 1, 4),
    (4, -1, 3), (-1, 0, 7), (3, 4, 1),
)
INITIAL = (2, 3, 5)
POISON = object()


def value(before, field, deps):
    return field + 1 + sum((i + 2) * before[i] for i in range(3)
                           if deps & (1 << i))


def reference(program):
    state = INITIAL
    for _, op in program:
        state = tuple(state[k] if deps < 0 else value(state, k, deps)
                      for k, deps in enumerate(op))
    return state


def check_plan(lib, program, expected, needed, limit, project):
    probes, inputs, calls = [], [], []
    state = list(INITIAL)

    def writes(job):
        probes.append(job[0])
        return sum(1 << k for k, deps in enumerate(job[1]) if deps >= 0)

    def reads(job, subset):
        inputs.append(job[0])
        bits = 0
        for k, deps in enumerate(job[1]):
            if subset & (1 << k):
                bits |= deps
        return bits

    def run(job, subset):
        calls.append((job[0], subset))
        before = tuple(state)
        for k, deps in enumerate(job[1]):
            if deps >= 0:
                if subset is None or subset & (1 << k):
                    state[k] = value(before, k, deps)
                else:
                    # Any accidental dependence will fail on this value.
                    state[k] = POISON

    p, spans, unprobed = lib.demand(program, needed, writes, reads, run,
                                    limit=limit, project=project)
    order = [i for i in (2, 1, 0, 2) if needed & (1 << i)]
    if [state[i] for i in order] != [expected[i] for i in order]:
        raise AssertionError((program, needed, limit, project))
    ids = [i for i, _ in calls]
    if ids != sorted(set(ids)) or ids[:unprobed] != list(range(unprobed)):
        raise AssertionError("incorrect forward replay")
    n = len(program)
    if probes != list(range(n - 1, n - p - 1, -1)) or inputs != ids[unprobed:][::-1]:
        raise AssertionError("incorrect probe accounting")
    partial = sum(s is not None for _, s in calls)
    cuts = p - len(inputs) + partial
    if spans > partial + min(p - cuts, cuts):
        raise AssertionError("excess stored spans")
    if limit is not None and p > limit * (cuts + 1):
        raise AssertionError("probe credit bound exceeded")


def fixed_destination(rows, lane):
    """A specialized route solver knows its dependency widths in advance."""
    old = [(i - 19) ** 2 for i in range(64)]
    out = [0] * 64
    cells = 0
    for j, toll in enumerate(rows):
        radius = len(rows) - 1 - j
        lo, hi = max(0, lane - radius), min(64, lane + radius + 1)
        for i in range(lo, hi):
            left = old[i - 1] if i else old[0]
            right = old[i + 1] if i < 63 else old[63]
            out[i] = toll[i] + min(left, old[i], right)
        cells += hi - lo
        old, out = out, old
    return (old[lane],), cells


def conditional_write(lib, keep_old):
    # The second operation may leave slot 0 unchanged when slot 1 is false.
    state = [0, 0]

    def run(job, subset):
        if job == 0:
            state[0] = 7
        elif state[1]:
            state[0] = 9

    def reads(job, subset):
        if job == 0:
            return 0
        return 3 if keep_old else 2

    lib.demand((0, 1), 1, lambda job: 1, reads, run)
    return state[0]


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import experiment as lib

    if conditional_write(lib, True) != 7 or conditional_write(lib, False) != 0:
        raise AssertionError("conditional write counterexample changed")
    for slots in (range(64), range(7, 14), range(0), (131, 0, 65, 65)):
        if list(lib.selected(lib.mask(slots))) != sorted(set(slots)):
            raise AssertionError("slot conversion mismatch")
    cases = 0
    for length in range(4):
        for sequence in product(OPS, repeat=length):
            program = list(enumerate(sequence))
            expected = reference(program)
            for needed in range(8):
                for limit, project in ((0, True), (1, True), (4, True),
                                       (None, True), (None, False)):
                    check_plan(lib, program, expected, needed, limit, project)
                    cases += 1

    for name, kind, jobs, outputs in lib.examples():
        expected, _ = lib.trial(kind, jobs, outputs, "direct")
        for mode in ("whole", "unbounded", "bounded"):
            actual, stats = lib.trial(kind, jobs, outputs, mode)
            if actual != expected:
                raise AssertionError((name, mode))
        if name == "route":
            answer, count = fixed_destination(jobs, outputs[0])
            if answer != expected or count != stats[1] or count != 225:
                raise AssertionError("route window mismatch")
    print(f"{cases} plan checks passed. All examples and the 225-cell route agree.")


if __name__ == "__main__":
    main()
