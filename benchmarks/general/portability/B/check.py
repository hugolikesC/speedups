"""Check generated proofs and independent first-match examples."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


def load_workload():
    spec = spec_from_file_location("photo_workload", Path(__file__).with_name("workload.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(rows, requests):
    # The photo desk's third field is the product number. Start a new
    # ordered scan for each placement without using either implementation.
    return tuple(next((i for i, row in enumerate(rows) if row[2] == wanted), -1)
                 for wanted in requests)


def signed31(x):
    return type(x) is int and -(1 << 30) <= x < (1 << 30)


def verify(module, rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(signed31(k) for k in requests)
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(signed31(x) for x in row)
        key = module.project(row)
        assert type(key) is int and key == row[2]
    want = reference(rows, requests)
    actual = module.special(rows, requests)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == want
    return actual


def edges(module):
    # Number 40000000 occurs first in a detail photo and later in a main
    # photo. File numbers repeat across departments. The last key is unique.
    data = [(i % 32 + 1, i // 32 + 1, 40000000 + i, 0, 2400, 1800)
            for i in range(256)]
    data[0] = (1, 1, 40000000, 1, 1200, 900)
    data[128] = (1, 5, 40000000, 0, 4800, 3600)
    rows = tuple(data)
    requests = tuple(40000000 + j for j in (0, 255, 4, 0, 128, 127, 128, 3, 8, 1, 255, 0))
    reply = verify(module, rows, requests)
    assert reply == (0, 255, 4, 0, -1, 127, -1, 3, 8, 1, 255, 0)
    assert verify(module, rows[::-1], requests)[0] == 127
    assert verify(module, rows, requests[::-1]) == reply[::-1]
    assert verify(module, rows, tuple(range(-12, 0))) == (-1,) * 12
    assert verify(module, rows, (40000001, 40000000) * 6) == (1, 0) * 6
    resized = tuple((dept, file, sku, view, 600, 800)
                    for dept, file, sku, view, _, _ in rows)
    assert verify(module, resized, requests) == reply


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions to run these checks")
    module = load_workload()
    saved = []
    prior = {}
    for seed in (1, 2):
        batch = module.cases(seed)
        assert type(batch) is dict and tuple(batch) == ("ordinary", "adverse")
        assert batch == load_workload().cases(seed)
        for name, pair in batch.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert len({row[0] for row in rows}) == 36
            assert len({row[2] for row in rows}) < len(rows)
            assert 1 < len(set(requests)) < len(requests)
            answer = verify(module, rows, requests)
            assert answer.count(-1) == (2 if name == "ordinary" else 1)
            assert any(i >= 0 for i in answer)
            if name in prior:
                before, old_requests, old_answer = prior[name]
                assert rows != before and requests != old_requests and answer != old_answer
            prior[name] = rows, requests, answer
            saved.append((answer, pair))
            print(seed, name, len(rows), "photos", len(requests), "placements")
    edges(module)
    for actual, pair in saved:
        assert actual == reference(*pair)
    print("All generated proofs, six edge cases and retained results passed")


if __name__ == "__main__":
    main()
