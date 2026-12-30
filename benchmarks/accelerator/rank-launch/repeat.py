"""A process-launch repeat with lighter Python controls. No packages needed for archive checks."""
import argparse
import collections
from importlib.machinery import ExtensionFileLoader, PathFinder
import os
from pathlib import Path
import subprocess
import sys
import sysconfig
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import driver as d

if not __debug__:
    raise SystemExit("Enable assertions")

PYTHON = ("File", "LeanFile", "Inline")
METHODS = PYTHON + ("Sortfile", "EagerCLI")
EMPTY = ("PythonEmpty", "SortfileEmpty")
LOCK = "repeat-jobs.json"
LEAN = """import sys
folder, limit, path = sys.argv[1:]
sys.path.insert(0, folder)
import rankfile
with open(path, "rb") as stream:
    data = stream.read()
sys.stdout.buffer.write(rankfile.rank(data, None if limit == "all" else int(limit)))
"""


def schedule(code):
    names = sorted(METHODS, key=lambda m: d.sha(f"repeat-1/{code}/{m}".encode()))
    shifts = [(0, 1, 4, 2, 3), (3, 2, 4, 1, 0)]
    orders = [[names[(i + j) % 5] for i in pattern] for pattern in shifts for j in range(5)]
    pairs = collections.Counter((x, y) for row in orders for x, y in zip(row, row[1:]))
    assert pairs == {(x, y): 2 for x in METHODS for y in METHODS if x != y}
    assert all(collections.Counter(col) == dict.fromkeys(METHODS, 2) for col in zip(*orders))
    return orders


def manifest():
    original = d.locked()
    cases = [dict(job, rounds=schedule(job["code"])) for job in reversed(original["cases"])
             if job["kind"] == "labels"]
    assert [j["code"] for j in cases] == ["D" + c for c in "ONMLKJIHGFEDCBA"]
    cases.append(dict(code="empty", input_sha=d.sha(b""), output_sha=d.sha(b""),
                      rounds=[list(EMPTY if i % 2 == 0 else EMPTY[::-1]) for i in range(10)]))
    sources = {n: d.checksum(HERE / n) for n in ("repeat.py", "REPEAT-PLAN.md")}
    sources[d.MANIFEST] = d.checksum(d.MANIFEST)
    return dict(sources=sources, cases=cases)


def locked():
    plan = d.read(LOCK)
    assert d.identity(plan) == d.identity(manifest()), "repeat manifest or source changed"
    return plan


def material(job):
    if job["code"] == "empty":
        return b"", b""
    data, expected, stats = d.prepare(job)
    assert all(job[k] == val for k, val in stats.items()), job["code"]
    return data, expected


def command(folder, method, job, path):
    if method == "PythonEmpty":
        return [sys.executable, "-IBS", "-c", "pass"]
    if method == "SortfileEmpty":
        return [str(folder / "sortfile"), "all", str(path)]
    if method == "LeanFile":
        count = "all" if job["limit"] is None else str(job["limit"])
        return [sys.executable, "-IBS", "-c", LEAN, str(folder), count, str(path)]
    cmd = d.command(folder, method, job, path)
    if method == "Inline":
        assert cmd[1] == "-IB"
        cmd[1] = "-IBS"
    return cmd


def environment(folder):
    info = d.binaries(folder)
    assert info == d.read(f"binaries{d.version()}.json"), "registered binaries differ"
    spec = PathFinder.find_spec("rankfile", [str(folder)])
    assert spec and isinstance(spec.loader, ExtensionFileLoader)
    assert Path(spec.origin) == folder / ("rankfile" + sysconfig.get_config_var("EXT_SUFFIX"))
    return info


def run(folder, timed):
    v = d.version()
    target = f"repeat{v}.json"
    if timed and (HERE / target).exists():
        raise SystemExit("Refusing to overwrite " + target)
    plan, seal = locked(), d.checksum(LOCK)
    prior = None
    if timed and v == "315":
        unpack("313", plan, None)
        prior = d.checksum("repeat313.json")
    info = environment(folder)
    nice = os.nice(0)
    records, calls = [], 0
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "input.tsv"
        for job in plan["cases"]:
            data, answer = material(job)
            path.write_bytes(data)
            matrix = []
            for order in (job["rounds"] if timed else job["rounds"][:1]):
                row = []
                for method in order:
                    cmd = command(folder, method, job, path)
                    start = perf_counter_ns() if timed else 0
                    p = subprocess.run(cmd, capture_output=True)
                    ns = perf_counter_ns() - start if timed else 0
                    if (p.returncode or p.stderr or p.stdout != answer or
                            d.sha(p.stdout) != job["output_sha"]):
                        raise RuntimeError(v, job["code"], method, len(matrix), p.returncode, p.stderr[:200])
                    del p
                    calls += 1
                    row.append(ns)
                matrix.append(row)
            assert d.sha(path.read_bytes()) == job["input_sha"]
            records.append([job["code"], job["output_sha"], matrix])
            print(v, job["code"], calls, "launches checked", flush=True)
    assert locked() == plan and d.checksum(LOCK) == seal
    assert environment(folder) == info and os.nice(0) == nice
    if timed:
        assert calls == 770
        if prior:
            assert prior == d.checksum("repeat313.json")
        record = dict(manifest=seal, prior=prior, environment=info, nice=nice,
                      launches=calls, data=records)
        d.save(target, dict(record, digest=d.identity(record)))


def unpack(v, plan, prior):
    raw = d.read(f"repeat{v}.json")
    assert raw.pop("digest") == d.identity(raw)
    assert set(raw) == {"manifest", "prior", "environment", "nice", "launches", "data"}
    assert raw["manifest"] == d.checksum(LOCK) and raw["prior"] == prior
    assert raw["environment"] == d.read(f"binaries{v}.json")
    assert type(raw["nice"]) is int and -20 <= raw["nice"] <= 19
    assert len(raw["data"]) == len(plan["cases"])
    values, calls = {}, 0
    for job, (code, digest, matrix) in zip(plan["cases"], raw["data"]):
        assert code == job["code"] and digest == job["output_sha"]
        assert len(matrix) == len(job["rounds"]) == 10
        times = values[code] = {m: [] for m in job["rounds"][0]}
        for order, row in zip(job["rounds"], matrix):
            assert type(row) is list and len(row) == len(order)
            for m, ns in zip(order, row):
                assert type(ns) is int and ns > 0
                times[m].append(ns)
                calls += 1
        assert all(len(t) == 10 for t in times.values())
    assert type(raw["launches"]) is int and calls == raw["launches"] == 770
    return raw["nice"], values


def twice(times):
    # Exact doubled median of ten integer durations.
    t = sorted(times)
    return t[4] + t[5]

def report():
    plan = locked()
    d.reference.self_test()
    for job in plan["cases"]:
        material(job)
    codes = [j["code"] for j in plan["cases"][:-1]]
    full = [j["code"] for j in plan["cases"][:-1] if j["limit"] is None]
    prefix = [c for c in codes if c not in full]
    blocks, decisions = [], []
    for v in d.VERSIONS:
        nice, raw = unpack(v, plan, None if v == "313" else d.checksum("repeat313.json"))
        obs = {c: {m: twice(t) for m, t in methods.items()} for c, methods in raw.items()}

        def total(m, group=codes):
            return sum(obs[c][m] for c in group)

        best = min(PYTHON, key=total)
        speed = total("Sortfile")
        decisions.append(2 * total(best) >= 3 * speed and 10 * total("EagerCLI") >= 11 * speed)
        blocks += [
            f"## CPython {d.read(f'binaries{v}.json')['python']}",
            "",
            f"The fastest fixed Python method was **{best}**. Its sum was "
            f"**{total(best)/speed:.4f}×** the Sortfile sum. EagerCLI took "
            f"**{total('EagerCLI')/speed:.4f}×** the Sortfile sum. "
            f"The parent recorded a nice value of {nice}.",
            "",
            "| Method | All files, ms | Full requests, ms | Prefixes, ms |",
            "| --- | ---: | ---: | ---: |",
        ]
        for m in METHODS:
            blocks.append(f"| {m} | {total(m)/2e6:.5f} | {total(m, full)/2e6:.5f} | "
                          f"{total(m, prefix)/2e6:.5f} |")
        blocks += [
            "",
            "Each ratio divides the control sum by the contender sum. Values above one favor "
            "the contender. Counts compare the 15 file medians.",
            "",
            "| Control | Contender | Ratio | Wins / ties / losses | Weakest file |",
            "| --- | --- | ---: | ---: | ---: |",
        ]
        for base, method in [("File", "LeanFile")] + [(m, "Sortfile") for m in (*PYTHON, "EagerCLI")]:
            deltas = [obs[c][base] - obs[c][method] for c in codes]
            score = f"{sum(t > 0 for t in deltas)} / {deltas.count(0)} / {sum(t < 0 for t in deltas)}"
            worst = min(codes, key=lambda c: obs[c][base] / obs[c][method])
            blocks.append(f"| {base} | {method} | {total(base)/total(method):.4f}× | {score} | "
                          f"{worst}, {obs[worst][base]/obs[worst][method]:.4f}× |")
        blocks += [
            "",
            "### Median milliseconds per file",
            "",
            "| Job | " + " | ".join(METHODS) + " |",
            "| --- |" + " ---: |" * len(METHODS),
        ]
        for c in codes:
            blocks.append(f"| [{c}](inputs/{c}.json) | " +
                          " | ".join(f"{obs[c][m]/2e6:.5f}" for m in METHODS) + " |")
        blocks += [
            "",
            f"In separate launches, isolated Python executing only `pass` took "
            f"{obs['empty']['PythonEmpty']/2e6:.5f} ms and Sortfile reading an empty file took "
            f"{obs['empty']['SortfileEmpty']/2e6:.5f} ms by median. They do different work. "
            "Neither time enters the results above.",
            "",
        ]
    result = "met" if all(decisions) else "missed"
    text = [
        "# Can lighter Python startup close the gap?",
        "",
        "[Plan](REPEAT-PLAN.md) · [Schedule](repeat-jobs.json) · "
        "[3.13 observations](repeat313.json) · [3.15 observations](repeat315.json) · "
        "[Original results](RESULTS.md)",
        "",
        f"**Sortfile {result} the combined target.** Both builds had to reach 1.50× over "
        "the fastest fixed Python control and 1.10× over EagerCLI.",
        "",
        "File runs the original script. LeanFile uses the same compiled extension with a short "
        "inline command and skips site initialization. Inline runs Python grouping without site "
        "initialization. EagerCLI and Sortfile share one executable per build. Only Sortfile "
        "can defer folding labels within that executable.",
        "",
        "All 1,500 primary launches and 40 diagnostics returned the exact bytes. The timer "
        "covers process creation through output collection and exit. Totals sum 15 medians "
        "of ten launches apiece. No observations were removed. Installation and compilation "
        "were separate. These are repeated synthetic workloads on one Mac with warm files.",
        "",
    ]
    return "\n".join(text + blocks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "rehearse", "trial", "tables", "verify"))
    parser.add_argument("--bin", type=Path)
    args = parser.parse_args()
    if args.action == "freeze":
        plan = manifest()
        for job in plan["cases"]:
            material(job)
        d.save(LOCK, plan)
        print("Locked", LOCK, d.checksum(LOCK))
    elif args.action in ("rehearse", "trial"):
        if not args.bin:
            parser.error("--bin requires the original interpreter-specific directory")
        run(args.bin.resolve(), args.action == "trial")
    elif args.action == "tables":
        sys.stdout.buffer.write(report().encode())
    else:
        assert report().encode() == (HERE / "REPEAT.md").read_bytes(), "repeat report differs"
        print("Verified both environments, 1,540 scheduled launches and the complete repeat report")


if __name__ == "__main__":
    main()
