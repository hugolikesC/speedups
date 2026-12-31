"""Check the order stream and the dashboard request format."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(record, width):
    assert type(record) is tuple and len(record) == width
    for field in record:
        assert type(field) is int and -(1 << 31) <= field < (1 << 31)


def check(seed, n, q):
    job = generate(seed, n, q)
    assert type(job) is tuple and len(job) == 2
    assert job == generate(seed, n, q)
    rows, reports = job
    assert type(rows) is tuple and len(rows) == n
    assert type(reports) is tuple and len(reports) == q
    for row in rows:
        validate(row, 2)
        units, margin = row
        assert 1 <= units <= 600 and (units <= 24 or units % 12 == 0)
        assert 20 * units - 420 <= margin <= 260 * units - 70
    for report in reports:
        validate(report, 4)
        left, right, lo, hi = report
        assert 0 <= left <= right <= n
        assert -2 <= lo <= 32 and -2 <= hi <= 1000
    if q:
        assert reports[0][0] < reports[0][1]
        assert reports[0][2] < reports[0][3]
    if q >= 30:
        assert len(set(reports)) < q // 2
    if n == 3000:
        assert any(margin < 0 for _, margin in rows)
        assert any(units >= 120 for units, _ in rows)
        assert any(lo > hi for _, _, lo, hi in reports)
        assert any(left > 0 and right < n for left, right, _, _ in reports)


if __name__ == '__main__':
    for seed in (1, 2, 17, 503):
        for n, q in ((1, 0), (1, 4), (3, 13), (127, 30), (3000, 700)):
            check(seed, n, q)
    assert generate(1, 127, 30) != generate(2, 127, 30)
    print('Order and report format checks passed.')
