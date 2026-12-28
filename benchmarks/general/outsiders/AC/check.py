"""Compare complete retrieval answers with the three supplied range methods."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def oracle(payload):
    _, route, costs, requests = payload
    answers = []
    for token, a, b in requests:
        if a == b:
            answers.append((token, 0))
            continue
        inside = sum(costs[route[j - 1]][route[j]] for j in range(a + 1, b))
        answers.append((token, costs[0][route[a]] + inside))
    return tuple(answers)


def verify(trial, payload):
    assert type(payload) is tuple and len(repr(payload)) < 2**20
    kind, data, matrix, queries = payload
    assert kind == "width" and type(data) is bytes and type(matrix) is tuple
    assert all(type(row) is bytes and len(row) == len(matrix) for row in matrix)
    assert all(0 < glyph < len(matrix) for glyph in data)
    assert type(queries) is tuple
    for query in queries:
        assert type(query) is tuple and all(type(v) is int for v in query)
        assert 0 <= query[1] <= query[2] <= len(data)
    expected = oracle(payload)
    assert len(repr(expected)) < 2**20
    retained = []
    for method in (trial.direct, trial.strong, trial.optimized, special):
        actual = method(payload)
        assert type(actual) is tuple and len(actual) == len(expected)
        for j, (pair, want) in enumerate(zip(actual, expected)):
            assert type(pair) is tuple and all(type(v) is int for v in pair)
            assert pair == want, (method.__name__, j, pair, want)
        retained.append(actual)
    return retained, expected


def edges(trial):
    costs = (bytes((0, 7, 11)), bytes((0, 3, 19)), bytes((0, 2, 5)))
    data = bytes((1, 2, 2, 1)) * 80
    verify(trial, ("width", b"", costs, ()))
    verify(trial, ("width", b"", costs, ((0, 0, 0),)))
    reset = ((5, 0, 2), (5, 1, 2), (2, 2, 2), (3, 1, 3), (5, 0, 2))
    _, result = verify(trial, ("width", data, costs, reset))
    assert result == ((5, 26), (5, 11), (2, 0), (3, 16), (5, 26))
    sparse = ((4, 3, 4), (5, 60, 65), (6, 311, 320), (7, 320, 320))
    verify(trial, ("width", data, costs, sparse))
    lengths = (0, 1, 63, 64, 65, 127, 128, 129, 191, 192, 193)
    boundaries = tuple((i, a, a + n) for a in (0, 1, 63, 64, 65)
                       for i, n in enumerate(lengths))
    verify(trial, ("width", data, costs, boundaries))
    common = tuple((j % 3, 1 + j % 30, 190 + j) for j in range(67))
    verify(trial, ("width", data, costs, common))


def main(path):
    spec = spec_from_file_location("range_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    labels = label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            assert payload != previous.get(name)
            saved.append(verify(trial, payload))
            _, route, _, requests = payload
            if name == "ordinary":
                for size in (30, 45, 60):
                    start = 0
                    for token, a, b in requests:
                        if token == size:
                            assert start == a and 1 <= b - a <= size
                            start = b
                    assert start == len(route)
            else:
                assert all(1 <= b - a <= 5 for _, a, b in requests)
            print(seed, name, len(route), len(requests), sum(b-a for _, a, b in requests))
        previous = jobs
    edges(trial)
    for answers, expected in saved:
        assert all(a == expected for a in answers)
    print("All ordered pairs, types and retained answers match.")


if __name__ == "__main__":
    main(argv[1])
