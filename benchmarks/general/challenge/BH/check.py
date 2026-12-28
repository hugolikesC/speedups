"""Run with the path to the comparison trial as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def exact(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for child, want in zip(got, expected):
            exact(child, want)
    else:
        assert got == expected


def verify(trial, job):
    want = trial.direct(job)
    exact(trial.strong(job), want)
    exact(trial.optimized(job), want)
    actual = competitor(job)
    exact(actual, want)
    return actual, want


def synthetic(kind, rng, width):
    pick = rng.randrange

    def value():
        if kind == "tiles":
            return rng.randbytes(5)
        if kind == "stock":
            return tuple(pick(20) for _ in range(3))
        if kind == "sections":
            return rng.choice(("", " A\r\n\n  B ", "Item", "C\t", "  "))
        return rng.choice(((1, 0), (0, 1), (-1, 0), (0, -1))) + (pick(20)-10, pick(20)-10)

    def write():
        degree = pick(3 if kind in ("tiles", "sections") else 2)
        sources = tuple(pick(width) for _ in range(degree))
        data = value()
        if kind == "tiles":
            data = data, rng.choice((0, 1, 127, 128, 255, 256))
        elif kind == "stock":
            data = data, value(), value()
        elif kind == "sections" and degree:
            data = "  " if degree == 1 else "Ref "
        return pick(width), sources, data

    def layer():
        return tuple(write() for _ in range(pick(2*width + 1)))

    start = tuple(value() for _ in range(width))
    program = [layer() for _ in range(13)]
    changes = [(0, 0, tuple(program)), (0, 0, ((),)*7)]
    program[:0] = [()]*7
    for i in range(24):
        at = pick(len(program) + 1)
        drop = pick(min(4, len(program)-at) + 1)
        new = tuple(layer() for _ in range(pick(4)))
        if i % 5 == 0 and program:
            new = (rng.choice(program),)
        program[at:at + drop] = new
        changes.append((at, drop, new))
    changes.extend(((0, len(program), ()), (0, 0, ()), (0, 0, (layer(),))))
    return kind, start, tuple(changes)


def main(path):
    spec = spec_from_file_location("comparison_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    retained = []
    for seed in (1, 2):
        rng = Random(seed)
        for job in trial.cases(seed).values():
            retained.append(verify(trial, job))
            kind, start, _ = job
            verify(trial, (kind, start, ()))
            for width in (1, 3, 5):
                verify(trial, synthetic(kind, rng, width))

    # Every other stage changes the demand. The first write is always dead.
    stage = ((0, (), "discard"), (1, (0, 1), "See "), (0, (1,), " "))
    reset = ((0, (), "Front"), (1, (), "Back"))
    edits = ((0, 0, (reset, stage, stage)), (0, 0, ((),)),
             (3, 0, (stage,)), (1, 1, ()), (0, 0, (reset,)), (1, 3, ()))
    verify(trial, ("sections", ("Intro", "Notes"), edits))
    for answer, reference in retained:
        exact(answer, reference)
    print("All full outputs, recursive types and retained replies agree.")


if __name__ == "__main__":
    main(argv[1])
