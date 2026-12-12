"""Untimed checks of the two synthetic streams and independent answer formulas."""
import cases


def dashboard(seed, batches):
    assert len(batches) == 72
    for i in range(0, 72, 4):
        visit = batches[i:i + 4]
        pins = visit[0][:3]
        assert len(set(pins)) == 3 and pins[0] in visit[0][3:]
        assert visit[0] == visit[3]
        districts = []
        for page in visit:
            assert page[:3] == pins and len(page) == 12
            first = int(page[3][1:])
            assert first in range(1, 82, 9)
            assert page[3:] == ["T%02d" % n for n in range(first, first + 9)]
            districts.append(divmod((first - 1) // 9, 3))
        a, b = districts[0]
        assert districts[1] != districts[2]
        assert all(abs(x - a) + abs(y - b) == 1 for x, y in districts[1:3])

    records = {n: (before, after) for n, before, after in cases.temperatures(seed)}
    assert sorted(records) == list(range(1, 82))

    def verify(key, value):
        before, after = records[int(key[1:])]
        if before is None or after is None:
            assert value is None
        else:
            assert type(value) is int and before + value == after

    return verify


def reports(seed, batches):
    assert len(batches) == 24
    for gauge, batch in enumerate(batches, 1):
        assert batch == ["G%02d/D%02d" % (gauge, day) for day in range(1, 29)]
    expected = {}
    for gauge, day, hours in cases.rainfall(seed):
        assert len(hours) == 24 and max(hours) <= 75
        wet = [v for v in hours if v > 0]
        peak = max(a + b + c for a, b, c in zip(hours, hours[1:], hours[2:]))
        expected[gauge, day] = "%d,%d,%d" % (sum(wet), len(wet), peak)
    assert len(expected) == 672

    def verify(key, value):
        gauge, day = key.split("/")
        assert type(value) is str and value == expected[int(gauge[1:]), int(day[1:])]

    return verify


def check(seed):
    data = list(cases.cases(seed))
    repeat = list(cases.cases(seed))
    names = ["h-dashboard", "h-gauge-reports"]
    assert [x[0] for x in data] == [x[0] for x in repeat] == names
    for entry, copy, oracle in zip(data, repeat, (dashboard, reports)):
        assert type(entry) is tuple and type(entry[0]) is str
        name, evaluate, batches = entry
        _, again, fresh = copy
        assert type(batches) is list and batches == fresh and batches is not fresh
        assert all(type(batch) is list for batch in batches)
        assert len(set(map(id, batches + fresh))) == 2 * len(batches)
        keys = [k for batch in batches for k in batch]
        other = [k for batch in fresh for k in batch]
        assert 450 <= len(keys) <= 1800 and all(type(k) is str for k in keys)
        assert len(set(map(id, keys + other))) == 2 * len(keys)
        assert len(set(keys)) == (81 if oracle is dashboard else 672)
        verify = oracle(seed, batches)
        for k in keys:
            verify(k, evaluate(k))
        for k in reversed(other):
            value = again(k)
            verify(k, value)
            assert evaluate(k) == value
        assert evaluate("unknown") is None
        print(f"{seed} {name} passed, {len(batches)} lists, {len(keys)} requests")


if __name__ == "__main__":
    for seed in (325741, 918353):
        check(seed)
