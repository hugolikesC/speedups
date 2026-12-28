"""Offline correctness, input contract, stability and discovery accounting."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random


def load():
    spec = spec_from_file_location("local_trial", Path(__file__).with_name("trial.py"))
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    return trial


def allowed(x, level=0):
    if type(x) is tuple:
        return level < 12 and all(allowed(y, level + 1) for y in x)
    if type(x) is int:
        return x.bit_length() <= 256
    if type(x) is str:
        return x.isascii()
    return type(x) in (bytes, bool) or x is None


def reference(payload):
    kind, path, tables, data, query = payload
    source = bytes(range(256))
    for stage in path:
        source = bytes(stage[b] for b in source)
    answers = []
    for table in tables:
        lookup = bytes(table[b] for b in source)
        stream = bytes(lookup[b] for b in data)
        if kind == "render":
            answers.append(stream)
        elif kind == "search":
            answers.append(stream.find(bytes(lookup[b] for b in query)))
        else:
            answers.append(bytes(sorted(set(stream))))
    return tuple(answers)


def verify(trial, payload):
    want = reference(payload)
    answers = []
    for method in (trial.direct, trial.strong, trial.optimized):
        got = method(payload)
        assert got == want and type(got) is tuple
        assert all(type(a) is type(b) for a, b in zip(got, want))
        answers.append(got)
    return answers, want


def stress(trial):
    identity = bytes(range(256))
    inverse = identity[::-1]
    merge = bytes([0, 0]) + identity[2:]
    # With stride four, the single 1 at the end is missed by sampling.
    rare = b"\0"*1023 + b"\1"
    alias = bytes([0, 1, 2, 3])*256
    for data in (b"", b"\0"*1024, rare, alias, identity*3):
        for kind in ("render", "cover", "search"):
            q = b"\1" if kind == "search" else b""
            verify(trial, (kind, (), (identity, merge, inverse, merge), data, q))
    # All pairs of binary mappings lifted to the full byte alphabet.
    maps = tuple(bytes(x) + identity[2:] for x in product(range(2), repeat=2))
    for a, b in product(maps, repeat=2):
        verify(trial, ("search", (a, b), (a, b, merge), rare, b"\1"))
    for seed in (1, 2):
        rng = Random(seed)
        for n in (0, 1, 255, 256, 257, 511, 512, 513, 767, 1025, 2057):
            data = bytes(rng.randrange(17) for _ in range(n))
            t = rng.randbytes(256)
            for kind in ("render", "search", "cover"):
                query = rng.choice((b"", b"\1", data[:3])) if kind == "search" else b""
                for path, outputs in (((), (t,)), ((t, inverse), (t, inverse, t))):
                    verify(trial, (kind, path, outputs, data, query))
        path = tuple(rng.randbytes(256) for _ in range(64))
        verify(trial, ("render", path, path[::-1], identity*5, b""))


def main():
    trial = load()
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    previous = {}
    print("seed case n k sample residual alphabet groups input_repr output_repr")
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        for name, payload in jobs.items():
            assert payload != previous.get(name)
            assert allowed(payload) and len(repr(payload)) < 2**20
            answers, want = verify(trial, payload)
            saved.append((answers, want))
            assert allowed(want) and len(repr(want)) < 2**20
            _, tables, data, query = trial._prepare(payload)
            keys = trial._alphabet(data, query)
            assert set(keys) == set(data).union(query) and len(keys) == len(set(keys))
            sample = data[::len(data)//256]
            residual = data.translate(None, bytes(set(sample + query)))
            print(seed, name, len(data), len(tables), len(sample), len(residual),
                  len(keys), len(set(map(keys.translate, tables))),
                  len(repr(payload)), len(repr(want)))
        previous = jobs
    stress(trial)
    assert all(all(a == want for a in replies) for replies, want in saved)
    print("All ordered results and saved replies match independent indexing.")


if __name__ == "__main__":
    main()
