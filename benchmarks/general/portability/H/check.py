"""Check the workload and compare first placements with a separate linear scan."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations, product
from pathlib import Path


def reference(rows, requests):
    answers = []
    for ticket in requests:
        issuer, serial = divmod(ticket, 1000)
        for index, row in enumerate(rows):
            if (row[2], row[3]) == (issuer, serial):
                answers.append(index)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def compare(app, rows, requests):
    expected = reference(rows, requests)
    for row in rows:
        actual = app.project(row)
        assert type(actual) is int and divmod(actual, 1000) == (row[2], row[3])
    result = app.special(rows, requests)
    assert type(result) is tuple and all(type(i) is int for i in result)
    assert result == expected
    return result


def check_layout(rows):
    assert len(rows) % 8 == 0
    sections = {}
    for i in range(0, len(rows), 8):
        page = rows[i:i+8]
        dept = page[0][1]
        assert all(r[:2] == (i//8 + 1, dept) for r in page)
        assert page[0][2:4] == (0, 1) and page[-1][2:4] == (0, 2)
        assert all(r[2] == dept for r in page[1:-1])
        sections.setdefault(dept, []).extend(r[3] for r in page[1:-1])
        boxes = [r[4:] for r in page]
        for x, y, w, h in boxes:
            assert 0 <= x < x+w <= 210 and 0 <= y < y+h <= 297
        for (x, y, w, h), (a, b, c, d) in combinations(boxes, 2):
            assert x+w <= a or a+c <= x or y+h <= b or b+d <= y
    assert set(sections) == set(range(1, 65))
    for serials in sections.values():
        assert len(serials) in (6, 12, 18)
        assert len(set(range(1, len(serials)+2)) - set(serials)) == 1


def check_case(app, name, job):
    assert type(job) is tuple and len(job) == 2
    rows, requests = job
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(r) is tuple and len(r) == 8 for r in rows)
    assert all(type(x) is int and -(1 << 30) <= x < (1 << 30)
               for part in (*rows, requests) for x in part)
    check_layout(rows)
    assert len({app.project(row) for row in rows}) < len(rows)
    assert 1 < len(set(requests)) < len(requests)
    answers = compare(app, rows, requests)
    assert -1 in answers and 0 in answers and 7 in answers
    if name == "adverse":
        assert answers.count(-1) == 2 and max(answers) < 48
    print(name, len(rows), "rows", len(requests), "tickets", answers.count(-1), "missing")
    return answers


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    spec = spec_from_file_location("proof_jobs", Path(__file__).with_name("workload.py"))
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    previous = {}
    for seed in (1, 2):
        jobs = app.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == app.cases(seed) and jobs["ordinary"][0] == jobs["adverse"][0]
        for name, job in jobs.items():
            answers = check_case(app, name, job)
            if name in previous:
                old_job, old_answers = previous[name]
                assert job[0] != old_job[0] and job[1] != old_job[1]
                assert answers != old_answers and old_answers == reference(*old_job)
            previous[name] = job, answers

    # Identical serials in different departments, repeat placements, issuer
    # zero, ticket order, missing references, and the highest local serial.
    for items in product(((0, 1), (2, 1), (3, 1), (2, 999)), repeat=5):
        rows = tuple((i+1, 2, issuer, serial, 12, 30, 90, 76)
                     for i, (issuer, serial) in enumerate(items))
        compare(app, rows, (2999, 1, 3001, 2001, 2001, -1, 0, 4001))
    book = ((1, 2, 2, 999, 12, 30, 90, 76), (2, 3, 3, 1, 12, 30, 90, 76))
    assert compare(app, book, (3001, 2999, 2999)) == (1, 0, 0)
    print("OK both seeds and 1024 short placement sequences")


if __name__ == "__main__":
    main()
