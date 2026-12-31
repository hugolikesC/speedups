"""Compare complete ordered batches with the assigned museum workload."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def compare(jobs, direct):
    expected = tuple(direct(*job) for job in jobs)
    result = solve(jobs)
    assert type(result) is tuple and result == expected
    for (kind, _, _), value in zip(jobs, result):
        if kind == "walk":
            assert type(value) is tuple
            assert all(type(pair) is tuple and len(pair) == 2 and
                       all(type(v) is int for v in pair) for pair in value)
        elif kind == "step":
            assert type(value) is tuple and all(type(v) is int for v in value)
        else:
            assert type(value) is int


def boundaries(app):
    mounts = ((1000, 2, 100, 70), (400, 1, 250, 40)) * 2
    bays = ((300, 5, 600, 80), (1000, 1, 650, 70)) * 2
    for table in (mounts[:1], mounts[:3], mounts, mounts + ((1050, 1, 110, 30),)):
        for stock in (bays[:1], bays):
            yield "sum", app.SPACE, {"mounts": table, "bays": stock}
    for n in (0, 1, 2, 18):
        yield "ranges", app.READINGS, {"n": n, "pace": 2, "settle": 120}
    program = (((1, 0, -1), (10, 1, 0)), ((1, 0, 0), (0, 1, 40)),
               ((1, 0, -1), (3, 1, 17)), ((1, 0, 0), (5, 1, 2)))
    for size in range(1, 5):
        for tick in (0, 1, size - 1, size, size + 1, 119, 120):
            yield "step", "", ((130, 0), program[:size], tick)
    queries = ((0, 0), (1, 3), (2, 4), (0, 200), (1, 199), (3, 1), (2, 0))
    yield "walk", "", ((2, 3, 0, 1), (35, 44, 66, 90), queries)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Provide the workload.py path")
    src = Path(sys.argv[1]).resolve(strict=True)
    assert src.name == "workload.py"
    sys.path.insert(0, str(src.parent))
    import workload
    assert Path(workload.__file__).resolve() == src
    compare((), workload.direct)
    compare(tuple(boundaries(workload)), workload.direct)
    for count in range(1, 129):
        jobs = workload.generate(23 * count - 1481, count)
        assert len(jobs) == count
        compare(jobs, workload.direct)
    print("Checked all sizes from 1 to 128 plus empty and boundary batches.")


if __name__ == "__main__":
    main()
