"""Exhaust the declared domain at each state on the two visible generator seeds."""
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2])]

import oracle
from speedups.accelerator import Accelerator


def run():
    rows = json.loads((HERE / "contracts.json").read_text(encoding="ascii"))
    engine = Accelerator(verify=True)
    streams = frames = requests = domain_keys = 0
    assert set(rows) == set(oracle.CODES)
    for code, record in rows.items():
        n = record["size"]
        assert type(n) is int and 0 <= n <= 4096
        assert bool(n) == (record["reason"] == "accepted")
        if not n:
            continue
        spec = spec_from_file_location("app", HERE.parent / code / "workload.py")
        app = module_from_spec(spec)
        spec.loader.exec_module(app)
        family = oracle.FAMILY[code]
        _, k = oracle.descriptor(app, family)
        for seed in (1, 2):
            for initial, stream in oracle.generate(app, family, seed, k).values():
                state = dict(initial)
                program = engine.watch(app.score, state) if state else engine.map(app.score)
                program = program.then(app.post)
                op = (program.top(k) if k else program).table(n)
                for changes, keys in stream:
                    state.update(changes)
                    lookup = state.__getitem__
                    raw = tuple(app.score(i, lookup) if state else app.score(i) for i in range(n))
                    values = tuple(map(app.post, raw))
                    assert all(type(i) is int for i in raw + values)
                    if record["octets"]:
                        assert 0 <= min(values) <= max(values) < 256, code
                    assert min(keys) >= 0 and max(keys) < n, code
                    expected = tuple(map(values.__getitem__, keys))
                    if k:
                        order = sorted(range(len(keys)), key=expected.__getitem__, reverse=True)
                        expected = tuple(order[:k])
                    assert op(keys, dict(changes) if state else None) == expected, code
                    frames += 1
                    requests += len(keys)
                    domain_keys += n
                streams += 1
    print(sys.version.split()[0], streams, frames, requests, domain_keys)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    run()
