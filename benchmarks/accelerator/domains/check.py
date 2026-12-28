"""Offline differential tests and mock evidence. No clock or public output."""
import argparse
from collections import Counter
from copy import deepcopy
from itertools import count, permutations
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tables
import trial as t
from fixtures import SPECS, inputs, reference
from methods import METHODS, check, ensure, run
from trial import r


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, FileExistsError):
        return
    raise AssertionError("invalid evidence accepted")


def edges(factory):
    for spec in SPECS:
        fields, _ = inputs(spec, 3)
        # Cover every key, duplicates at a rank boundary, no work, and every band changing.
        all_keys = bytes(range(256)) if spec.binary else tuple(range(spec.size))
        repeated = all_keys[:1] * (spec.k+5)
        minimum = repeated[:spec.k]
        edited = tuple((k, v+1) for k, v in fields)
        frames = ((minimum, ()), (all_keys, ()), (repeated, edited), (all_keys[::-1], edited))
        if spec.task == "clean":
            frames += ((b"\x00\x01\r\x7f", ()),)
        payload = fields, frames
        expected = reference(spec, payload)
        for name in METHODS:
            check(run(name, factory, spec, payload), expected)
    reject(check, ((True,),), ((1,),))
    reject(check, (bytearray(),), (b"",))


def fake_record(tag, pin, rows):
    timed = deepcopy(rows)
    for row in timed.values():
        order = row["order"]
        ensure(Counter(order[0]) == Counter(METHODS), "warm order")
        for i in (1, 5):
            block = order[i:i+4]
            ensure(all(Counter(col) == Counter(METHODS) for col in zip(*block)), "position balance")
            pairs = Counter(p for seq in block for p in zip(seq, seq[1:]))
            ensure(pairs == Counter(permutations(METHODS, 2)), "neighbor balance")
        row["ns"] = [[(i or 999)*(1+METHODS.index(m)) for m in seq] for i, seq in enumerate(order)]
        ensure(tables.medians(row) == dict(zip(METHODS, (9, 18, 27, 36))), "median or warm-up")
    env = dict(python=tag+".0", os="Linux", machine="x86_64", hash_seed=t.HASH_SEED)
    return dict(runtime=env, freeze=r.stamp(pin), rows=timed)


def tests(files):
    data = t.jobs()
    pin = t.manifest(data, r.hashes(files))
    if (r.HERE/"sources.json").exists():
        ensure(r.wire(t.locked(data)) == r.wire(pin), "registration drift")
    with r.engine(files) as factory:
        edges(factory)
        rows = t.execute(data, factory)
        tiny = {k: v for k, v in data.items() if k.startswith("header/")}
        mock = t.execute(tiny, factory, count(0, 23).__next__)
        for row in mock.values():
            ensure(row["ns"] == [[23]*4]*9, "timer scope")
    records = [fake_record(tag, pin, rows) for tag in tables.BUILDS]
    text = "\n".join(tables.results(data, pin, records))
    ensure("quotes" in text and "loss" in text, "missing adverse rows")
    for field in ("order", "ns", "work"):
        bad = deepcopy(records[0])
        job = next(iter(bad["rows"].values()))
        if field == "order":
            job[field][3].reverse()
        elif field == "ns":
            job[field][1][0] = True
        else:
            job[field]["Direct"][0][0] -= 1
        reject(t.validate, bad, data, pin)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"mock.json"
        r.save(path, records[0])
        reject(r.save, path, records[0])
        ensure(r.read(path) == records[0], "round trip")
        path.write_bytes(path.read_bytes()+b" ")
        reject(r.read, path)
    print("Verified", len(data), "jobs, edge cases, work, design and mock data.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    tests(r.sources(t.COMMIT, t.PACKAGE, args.source))
