"""Check a reviewed trial module supplied on the command line."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def check(target, job):
    data, table, windows = job
    assert type(job) is tuple and type(data) is bytes
    assert type(table) is tuple and len(table) == 256
    assert all(type(x) is bytes for x in table)
    assert type(windows) is tuple
    assert all(type(w) is tuple and len(w) == 2 and type(w[0]) is type(w[1]) is int
               and 0 <= w[0] <= w[1] <= len(data) for w in windows)
    expected = tuple(bytes(x for i in range(a, b) for x in table[data[i]])
                     for a, b in windows)
    assert max(len(repr(job)), len(repr(expected))) < 2**20
    for method in (target.direct, target.strong, target.optimized, special):
        actual = method(job)
        assert type(actual) is tuple and all(type(x) is bytes for x in actual)
        assert actual == expected, method.__name__
    return expected


def edges(target, catalog_table):
    sample = b'A & B\n4 < x > 1'
    result = check(target, (sample, catalog_table, ((0, len(sample)), (5, 6))))
    assert result == (b'A &amp; B<br>4 &lt; x &gt; 1', b'<br>')
    check(target, (b'', catalog_table, ()))
    check(target, (b'', catalog_table, ((0, 0), (0, 0))))
    check(target, (sample, catalog_table, ((0, len(sample)),)))

    data = bytes((255, 0, 1, 2, 3, 1, 0))
    windows = tuple((a, b) for b in range(len(data), -1, -1) for a in range(b + 1))
    windows += ((1, 4), (1, 4), (0, 0), (4, 7))
    for edits in ({}, {0: b''}, {0: b'\x01', 1: b'\x02', 2: b'\x02\x02', 3: b''},
                  {0: b'\x01', 1: b'\x00'}, {i: b'' for i in range(256)}):
        table = tuple(edits.get(i, bytes((i,))) for i in range(256))
        check(target, (data, table, windows))
        check(target, (data, table, ((6, 7), (2, 3), (0, 2), (2, 3), (3, 3))))


def main(path):
    spec = spec_from_file_location('reviewed_trial', path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    labels = label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    previous = {}
    print('seed case source_bytes windows requested_bytes covered_bytes output_bytes')
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('ordinary', 'adverse')
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert previous.get(name) != job
            previous[name] = job
            expected = check(target, job)
            saved.append((special(job), expected))
            data, table, windows = job
            covered = {i for a, b in windows for i in range(a, b)}
            print(seed, name, len(data), len(windows), sum(b-a for a, b in windows),
                  len(covered), sum(map(len, expected)))
    edges(target, table)
    assert all(actual == expected for actual, expected in saved)
    print('All full replies, types, ordering and retained results passed.')


if __name__ == '__main__':
    main(argv[1])
