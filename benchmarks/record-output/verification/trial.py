"""Paired cold and changed JSON replies. Run --help for record and replay modes."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve()
FILES = {"old": HERE.with_name("before.py"),
         "fixed": HERE.parents[3] / "speedups" / "snapshots.py"}
PINS = {
    "old": "787312ffc07fbb2ae6736dc546eac1c3e77805f89da9c4a84a663efa3bfd31b2",
    "fixed": "7447bf105d9fd701c12e91c2e52d7f209c32bbb17d481dbbbd065bce8eb0ef0d",
    "inputs": "9fc98f67472919b7a28e9020b39e0247e3f84621e9382c87718d74624070cfbe",
}
CASES = ("A-first", "A-second", "singleton", "distinct-96", "collide-96", "replace-144")
METHODS = ("old", "fixed", "direct", "memo")
ROUNDS, REPLAYS = 12, 7
DUMP = json.JSONEncoder(ensure_ascii=True, allow_nan=False, check_circular=False,
                        separators=(",", ":")).encode


def compact(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fixture(name):
    table = {f"row/{i:03d}": i for i in range(144)}
    values = {i: [i] for i in range(144)}
    changed, data = table.copy(), values.copy()
    modulus = (2**61 - 1) * (2**31 - 1)
    if name in ("A-first", "A-second"):
        data.update({144: ["A"], 145: ["B" * 4096]})
        single = 0 if name == "A-first" else 1
        for i in range(96):
            changed[f"row/{i:03d}"] = 144 if i == single else 145
    else:
        n = {"singleton": 1, "replace-144": 144}.get(name, 96)
        for i in range(n):
            version = 144 + i
            if n == 96:
                version = modulus * (i + 1) + (144 if name == "collide-96" else version)
            changed[f"row/{i:03d}"] = version
            data[version] = [144 + i]
        if n == 96 and len(set(map(hash, data))) != (145 if name == "collide-96" else 240):
            raise ValueError("integer hashes do not give the requested collision pattern")
    return (table, values), (changed, data)


def oracle(frames):
    return tuple(compact([[k, values[table[k]]] for k in sorted(table)]) + b"\n"
                 for table, values in frames)


def full(table, values):
    rows = [(k, values[table[k]]) for k in sorted(table)]
    return (DUMP(rows) + "\n").encode("ascii")


def direct(frames):
    return full(*frames[0]), full(*frames[1])


def memo(frames):
    # Control specialized to two nonempty replies with exactly the same names.
    starts = [(k, "[" + DUMP(k) + ",") for k in sorted(frames[0][0])]
    known, answers = {}, []
    for table, values in frames:
        parts = ["["]
        for key, start in starts:
            version = table[key]
            payload = known.get(version)
            if payload is None:
                known[version] = payload = DUMP(values[version])
            parts.extend((start, payload, "],"))
        parts[-1] = "]]\n"
        answers.append("".join(parts).encode("ascii"))
    return tuple(answers)


def paired(source, name):
    # Load exactly the checked source bytes, independent of cached bytecode.
    scope = {"__name__": name}
    exec(compile(source, name + ".py", "exec"), scope)
    encoder = scope["SnapshotEncoder"]

    def run(frames):
        encode = encoder().encode
        return encode(*frames[0]), encode(*frames[1])
    return run


def schedule(r):
    for case in CASES[r % 6:] + CASES[:r % 6]:
        # Williams order. In four rounds every directed neighbor pair occurs once.
        for i in (0, 1, 3, 2):
            yield case, METHODS[(r + CASES.index(case) + i) % 4]


def timed(fn, frames, expected):
    start = perf_counter_ns()
    actual = fn(frames)
    elapsed = perf_counter_ns() - start
    if actual != expected or any(type(v) is not bytes for v in actual):
        raise ValueError("output mismatch")
    return elapsed


def run(sources, inputs, expected):
    methods = {k: paired(source, k) for k, source in sources.items()}
    methods.update(direct=direct, memo=memo)
    samples = []
    for r in range(-1, ROUNDS):  # Exclude one complete warmup round.
        for case, name in schedule(r):
            times = [timed(methods[name], inputs[case], expected[case]) for _ in range(REPLAYS)]
            if r >= 0:
                samples.append([case, name, times])
    if digest(compact(inputs)) != PINS["inputs"]:
        raise ValueError("input changed during run")
    return samples


def verify(path, plan):
    raw = path.read_bytes()
    body, checksum = json.loads(raw)
    if type(body) is not dict or raw != compact([body, checksum]) + b"\n":
        raise ValueError("unexpected record encoding")
    if digest(compact(body)) != checksum or body.keys() != {"plan", "runtime", "samples"}:
        raise ValueError("record checksum or structure")
    if compact(body["plan"]) != compact(plan):
        raise ValueError("protocol, pins or reference outputs differ")
    runtime = body["runtime"]
    if type(runtime) is not list or len(runtime) != 4 or not all(type(s) is str for s in runtime):
        raise ValueError("runtime metadata")
    order = [pair for r in range(ROUNDS) for pair in schedule(r)]
    samples = body["samples"]
    if type(samples) is not list or len(samples) != len(order):
        raise ValueError("wrong number of blocks")
    for pair, (case, name, times) in zip(order, samples):
        if pair != (case, name) or type(times) is not list or len(times) != REPLAYS:
            raise ValueError("unexpected schedule or block size")
        if not all(type(n) is int and n > 0 for n in times):
            raise ValueError("invalid elapsed time")
    return body


def report(body):
    print(*body["runtime"])
    print("case           old us   fixed us  direct us   memo us   old/fixed  direct/fixed  memo/fixed")
    for case in CASES:
        blocks = {m: [sum(t) / REPLAYS / 1000 for c, k, t in body["samples"]
                      if (c, k) == (case, m)] for m in METHODS}
        costs = [median(blocks[m]) for m in METHODS]
        ratios = [median(a / b for a, b in zip(blocks[m], blocks["fixed"]))
                  for m in ("old", "direct", "memo")]
        print(f"{case:12s} {costs[0]:8.2f} {costs[1]:10.2f} {costs[2]:10.2f} {costs[3]:9.2f}"
              f" {ratios[0]:11.3f} {ratios[1]:13.3f} {ratios[2]:11.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="time the trial and write a new file")
    action.add_argument("--verify", type=Path, help="check a recording offline without timing")
    action.add_argument("--report", type=Path, nargs="+", help="verify and tabulate recordings")
    args = parser.parse_args()
    sources = {k: p.read_bytes() for k, p in FILES.items()}
    inputs = {k: fixture(k) for k in CASES}
    pins = {k: digest(s) for k, s in sources.items()}
    pins["inputs"] = digest(compact(inputs))
    if pins != PINS:
        raise ValueError("pinned sources or generated inputs changed")
    expected = {k: oracle(v) for k, v in inputs.items()}
    plan = {"sha256": dict(pins, trial=digest(HERE.read_bytes())), "warmup_rounds": 1,
            "rounds": ROUNDS, "replays": REPLAYS, "unit": "ns",
            "outputs": {k: [[len(x), digest(x)] for x in pair] for k, pair in expected.items()}}
    if args.out:
        runtime = [platform.python_implementation(), platform.python_version(),
                   sys.platform, platform.machine()]
        body = {"plan": plan, "runtime": runtime, "samples": run(sources, inputs, expected)}
        with args.out.open("xb") as f:
            f.write(compact([body, digest(compact(body))]) + b"\n")
    if args.report:
        for path in args.report:
            print(path.name)
            report(verify(path, plan))
    else:
        verify(args.out or args.verify, plan)
        print("Verified", (args.out or args.verify).name)


if __name__ == "__main__":
    main()
