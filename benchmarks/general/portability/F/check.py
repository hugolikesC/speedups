"""Run with python3 -B -bb check.py."""

import workload


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def reference(rows, requests):
    """Decode each request and compare the two original fields in order."""
    result = []
    for wanted in requests:
        department, drawing = divmod(wanted, 100_000)
        for i, row in enumerate(rows):
            if row[2] == department and row[3] == drawing:
                result.append(i)
                break
        else:
            result.append(-1)
    return tuple(result)


def verify(rows, requests):
    for row in rows:
        key = workload.project(row)
        printed = str(row[2]) + str(row[3]).zfill(5)
        require(type(key) is int and key == int(printed), "incorrect ticket code")
    got = workload.special(rows, requests)
    require(type(got) is tuple and all(type(x) is int for x in got), "answer types")
    require(got == reference(rows, requests), "first position or request order")
    return got


def integer(x):
    return type(x) is int and -(1 << 30) <= x < (1 << 30)


def inspect_pair(pair):
    require(type(pair) is tuple and len(pair) == 2, "case shape")
    rows, requests = pair
    require(type(rows) is tuple and 256 <= len(rows) <= 2048, "row count")
    require(type(requests) is tuple and 12 <= len(requests) <= 96, "request count")
    require(len(rows) * len(requests) <= 120_000, "job size")
    require(all(integer(w) for w in requests), "request type")
    require(all(type(row) is tuple and len(row) == 5 and all(map(integer, row))
                for row in rows), "row types")
    require(all(0 <= shift < 14 and ticket > 0 and 10 <= dept <= 49
                and 0 <= drawing < 100_000 and units > 0
                for shift, ticket, dept, drawing, units in rows), "field bounds")
    require(len({r[1] for r in rows}) == len(rows), "duplicate ticket")
    require(rows == tuple(sorted(rows)), "dispatch sequence")
    require(len({r[2] for r in rows}) == 40, "department coverage")
    require(len({(r[2], r[3]) for r in rows}) < len(rows), "no repeat lots")
    require(len(set(requests)) > 1, "single request key")


def generated():
    previous = {}
    for seed in (1, 2):
        jobs = workload.cases(seed)
        require(type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse"), "case keys")
        saved = {}
        for name, pair in jobs.items():
            inspect_pair(pair)
            rows, requests = pair
            if name in previous:
                require(all(a != b for a, b in zip(previous[name], pair)), "seed variation")
            got = verify(rows, requests)
            misses, distinct = (8, 72) if name == "ordinary" else (70, 80)
            require(got.count(-1) == misses and len(set(requests)) == distinct, "traffic mix")
            saved[name] = got
            print(seed, name, len(rows), "rows", len(requests), "requests", misses, "misses")
        require(jobs["ordinary"][0] == jobs["adverse"][0], "different dispatch books")
        require(jobs == workload.cases(seed), "inconsistent generation")
        for name in reversed(jobs):
            require(verify(*jobs[name]) == saved[name], "call order")
        previous = jobs


def edges():
    # Same item in two departments, same shift, later lot with a different size.
    rows = ((0, 41, 10, 7, 80), (0, 42, 11, 7, 80), (0, 43, 10, 7, 1),
            (1, 44, 10, 0, 2), (1, 45, 99, 99_999, 12))
    requests = (1_000_007, 1_100_007, 1_000_000, 9_999_999, 1_000_007,
                1_100_000, -1, 0, 1_000_009)
    require(verify(rows, requests) == (0, 1, 3, 4, 0, -1, -1, -1, -1), "tie handling")
    # A large repeated run followed by a lone late ticket.
    many = tuple((i // 200, i + 1, 12, 99, i + 1) for i in range(2047))
    many += ((13, 2048, 12, 100, 1),)
    wanted = (1_200_100, 1_200_099, 1_200_101) * 4
    require(verify(many, wanted) == (2047, 0, -1) * 4, "endpoints")
    verify(rows, ())
    verify((), requests)


if __name__ == "__main__":
    generated()
    edges()
    print("ok")
