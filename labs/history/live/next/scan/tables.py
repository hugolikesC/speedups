"""Verify the ten scan recordings locally and print a Markdown comparison."""

import argparse
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
VERSIONS = {"313": "3.13", "315": "3.15"}
PROGRAMS = {"engine": "session.py", "lazy": "measure.py", "test": "bench.py",
            "controls": "trial.py", "pair": "study.py"}
HISTORIES = {"transfer": "Transfer", "speedups": "speedups"}
NAMES = {"csv": "CSV", "paths": "Paths", "jsonl": "JSONL", "raster": "Raster",
         "text": "Text", "csv_equal": "CSV equal"}
SIZES = {64: "64 B", 512: "512 B", 2048: "2 KiB", 65536: "64 KiB",
         2**20: "1 MiB", 16 * 2**20: "16 MiB"}


def require(condition, why):
    if not condition:
        raise ValueError(why)


def read(study, tag):
    directory = HERE / study
    path = directory / f"py{tag}.json"
    # Separate interpreters avoid collisions between the studies' local imports.
    subprocess.run([sys.executable, "-I", "-B", "-S", directory / PROGRAMS[study],
                    "--verify", path], cwd=directory, stdout=subprocess.DEVNULL, check=True)
    data = json.loads(path.read_bytes())
    require(data["implementation"] == "CPython"
            and data["python"].startswith(VERSIONS[tag] + "."), f"interpreter in {path}")
    if study in ("test", "pair"):
        require(data["mode"] == "full", f"smoke run in {path}")
    return data


def load():
    data = {s: {tag: read(s, tag) for tag in VERSIONS} for s in PROGRAMS}
    records = [r for study in data.values() for r in study.values()]
    for field in ("system", "machine", "compiler"):
        require(len({r[field] for r in records}) == 1, field)
    require(len({r["builds"]["default"]["backend"] for r in records}) == 1, "default build")
    require(len({r["git"] for r in records if "git" in r}) == 1, "Git versions")
    for tag in VERSIONS:
        require(len({series[tag]["python"] for series in data.values()}) == 1, "Python versions")
    for history in HISTORIES:
        cases = [data[s][t]["cases"][history] for s in ("engine", "lazy") for t in VERSIONS]
        require(all(c["ids"] == cases[0]["ids"] for c in cases), "Git histories")
        require(cases[2]["eligibility"] == cases[3]["eligibility"], "activation inputs")
    return data


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|---|" + "---:|" * (len(header) - 1))
    for row in rows:
        require(len(row) == len(header), "table width")
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def ms(ns):
    return f"{ns / 1e6:,.2f}"


def ratio(value):
    return f"{value:.3f}×"


def paired(values, a, b):
    x, y = values[a], values[b]
    wins = sum(v < u for u, v in zip(x, y, strict=True))
    losses = sum(v > u for u, v in zip(x, y, strict=True))
    return f"{ratio(median(x) / median(y))} ({wins}–{losses})"


def sessions(study, deferred):
    extra = ["Default", "Lazy", "Chunks / lazy", "Default / lazy", "Lazy − chunks"] if deferred else [
        "Portable", "Default", "Chunks / portable", "Chunks / default"]
    methods = ["memory", "chunks", extra[0].lower(), extra[1].lower()]
    rows = []
    for tag, version in VERSIONS.items():
        for key, name in HISTORIES.items():
            runs = study[tag]["cases"][key]["runs"][1:]
            require(len(runs) == 8, "session rounds")
            values = {m: [r["samples"][m]["total_ns"] for r in runs] for m in methods}
            med = {m: median(v) for m, v in values.items()}
            minimum = min(med.values())
            times = [f"**{ms(v)}**" if v == minimum else ms(v) for v in med.values()]
            if deferred:
                end = [paired(values, "chunks", "lazy"), paired(values, "default", "lazy"),
                       f"{(med['lazy'] - med['chunks']) / 1e6:+.2f}"]
            else:
                end = [paired(values, "chunks", method) for method in ("portable", "default")]
            rows.append([version, name, *times, *end])
    table(["Python", "History", "Memory", "Chunks", *extra], rows)


def jobs(data):
    print("## Complete Git sessions\n")
    print("Times are median milliseconds for eight balanced rounds after one excluded warmup. "
          "Each session includes startup, sequential requests with full replies, any worker "
          "library load and shutdown. **Bold** marks the minimum of the four medians in that row. "
          "A / B divides medians. Parentheses give B’s paired round wins–losses against A, "
          "omitting ties.\n")
    print("Transfer reads 1 GiB across eight generated snapshots. The speedups history has "
          "16 revisions. Memory trusts Git’s object IDs. Chunks verifies them and uses "
          "built-in counts. Portable and default verify them and load the scanner at startup. "
          "The [eager](engine/PLAN.md) and deferred experiments have separate controls.\n")
    sessions(data["engine"], False)
    predictions = []
    for key, label in HISTORIES.items():
        info = data["lazy"]["313"]["cases"][key]["eligibility"]
        first = info["first_request"]
        predicted = "no activation" if first is None else f"request {first}"
        predictions.append(f"{predicted} for {label} ({info['eligible_bytes']:,} eligible bytes)")
    print("### Deferred loading\n")
    print("The [lazy plan](lazy/PLAN.md) counts newly requested blobs of at least 8 KiB "
          "toward a 16 MiB trigger. The current header counts. The recorded sizes predict "
          + " and ".join(predictions) + ". Timed workers did not log activation. "
          "A positive final column is extra time in milliseconds versus chunks.\n")
    sessions(data["lazy"], True)


def setup(data):
    print("## Separate setup observations\n")
    print("Each cell lists milliseconds in build order. Build covers compilation and linking. "
          "Load covers constructing the measurement helper’s scanner. Worker startup is already "
          "inside the session times. The lazy trial builds both libraries and uses only default. "
          "Dashes indicate no separate load observation. Links open the raw records.\n")
    rows = []
    for study, title in (("engine", "Git"), ("lazy", "Lazy"), ("test", "Built-ins"),
                         ("controls", "C controls"), ("pair", "Pairs")):
        variants = (["one", "two"] if study == "controls" else []) + ["portable", "default"]
        cells = [title + " " + " ".join(f"[{v}]({study}/py{tag}.json)" for tag, v in VERSIONS.items()),
                 ", ".join(variants)]
        for tag in VERSIONS:
            builds = data[study][tag]["builds"]
            for field in ("build_ns" if study == "controls" else "ns", "load_ns"):
                cells.append(", ".join(ms(builds[m][field]) for m in variants)
                             if field in builds[variants[0]] else "—")
        rows.append(cells)
    table(["Study", "Order", "3.13 build", "3.13 load", "3.15 build", "3.15 load"], rows)


def medians(rounds, n):
    require(len(rounds) == n, "wrong number of rounds")
    return {key: median(r["ns"][key] for r in rounds) for key in rounds[0]["ns"]}


def isolated(test, controls):
    print("## LF and TAB in bytearrays\n")
    print("Each entry divides the named method’s median by the default build’s median "
          "in the same trial series. Above 1× favors default. The [built-in comparison](test/README.md) "
          "uses two counts and six measured rounds. The [C controls](controls/README.md) use "
          "eight measured rounds. Simple C takes the smaller of the one-loop and two-loop "
          "medians. Portable uses the same 8-bit counters as default without explicit NEON. "
          "All native calls include the Python wrapper. Warmups are excluded.\n")
    rows, files = [], []
    for group in zip(*(test[t]["cases"] for t in VERSIONS),
                     *(controls[t]["cases"] for t in VERSIONS), strict=True):
        info = group[2]["info"]
        require(info == group[3]["info"] and all({k: c[k] for k in info} == info
                for c in group[:2]), "inconsistent LF/TAB inputs")
        cells = []
        for v, version in enumerate(VERSIONS.values()):
            raw = medians(group[v]["rounds"], 6)
            ctl = medians(group[v + 2]["rounds"][1:], 8)
            if info["kind"] == "file":
                require(info["iterations"] == 1, "expected single file pass")
                files.append([version, "Test", ms(raw["builtin"]), "—", "—", ms(raw["portable"]),
                              ms(raw["default"]), ratio(raw["builtin"] / raw["default"])])
                files.append([version, "C", "—", ms(ctl["one"]), ms(ctl["two"]),
                              ms(ctl["portable"]), ms(ctl["default"]),
                              ratio(min(ctl["one"], ctl["two"]) / ctl["default"])])
            else:
                cells.extend([ratio(raw["builtin"] / raw["default"]),
                              ratio(min(ctl["one"], ctl["two"]) / ctl["default"]),
                              ratio(ctl["portable"] / ctl["default"])])
        if cells:
            label = "Log" if info["distribution"] == "mixed" else "All LF"
            rows.append([label + " " + SIZES[info["size"]], *cells])
    table(["Buffer", *(f"{version} {label}" for version in VERSIONS.values()
                       for label in ("built-in", "simple C", "portable"))], rows)
    print("### Repeated log file reads\n")
    print("Median milliseconds for one open, scan and close of 32 MiB plus 37 bytes in "
          "64 KiB blocks after priming. The baseline is the built-in count pair in Test "
          "and the smaller one-loop or two-loop median in the separate C comparison.\n")
    table(["Python", "Series", "Built-in", "One loop", "Two loops", "Portable",
           "Default", "Baseline / default"], files)


def pairs(study):
    print("## Other target bytes\n")
    print("The [pair study](pair/PLAN.md) uses direct built-in counts as the numerator "
          "and BytePair with the default library as the denominator. Direct counts once "
          "for equal targets and twice otherwise. BytePair uses two built-ins below "
          "2,048 bytes. CSV equal reuses the CSV bytes. Ratios use eight measured rounds "
          "after a separate one-pass warmup. Files contain 8 MiB plus 733 bytes, read "
          "in 1 MiB blocks after priming. The last two columns are median file milliseconds.\n")
    rows, summary, setup_rows = [], [], []
    for tag, version in VERSIONS.items():
        data = study[tag]
        performance = {m: [] for m in ("builtin", "portable", "default")}
        for material, title in NAMES.items():
            cases = [i for i in data["cases"] if i["distribution"] == material]
            require([i["size"] for i in cases] == [512, 65536, 2**20, 8 * 2**20 + 733], "pair sizes")
            label = f"{title} ({cases[0]['first']}, {cases[0]['second']})"
            row = [version, label]
            for item in cases:
                values = medians(item["rounds"], 8)
                for m in performance:
                    performance[m].append(values["direct"] / values[m])
                row.append(ratio(performance["default"][-1]))
            rows.append([*row, ms(values["direct"]), ms(values["default"])])
        setup_cells = []
        for method, ratios in performance.items():
            summary.append([version, method, f"{sum(r > 1 for r in ratios)}/{len(ratios)}",
                            ratio(min(ratios)), ratio(median(ratios)), ratio(max(ratios))])
            costs = [s[method] / 1e3 for s in data["setup_ns"].values()]
            setup_cells.append(f"{min(costs):,.2f}–{max(costs):,.2f}")
        setup_rows.append([version, *setup_cells])
    table(["Python", "Material (byte values)", "512 B", "64 KiB", "1 MiB", "File",
           "Direct ms", "Default ms"], rows)
    print("Each case has equal weight below. Wins count cases with a lower median than "
          "direct. The range and median are across case ratios. Builtin is BytePair "
          "without a library.\n")
    table(["Python", "Method", "Wins", "Min direct / method", "Median", "Max"], summary)
    print("Constructor times in microseconds, minimum–maximum over six materials. "
          "The first portable setup can include importing ctypes. Each object serves "
          "four cases. The separate setup and warmup clocks stay outside the ratios.\n")
    table(["Python", "Builtin", "Portable", "Default"], setup_rows)


def report(data):
    base = data["engine"]["313"]
    other = data["engine"]["315"]
    backend = base["builds"]["default"]["backend"]
    print("# Counting two byte values in Git histories, buffers and files\n")
    print(f"CPython {base['python']} and {other['python']} on {base['system']} "
          f"{base['machine']} with {base['compiler']} and Git {base['git'].removeprefix('git version ')}. "
          f"The default build reports `{backend}`. These are observations on one host. "
          "Run `python3 -B tables.py --check` to verify all ten records offline.\n")
    jobs(data)
    setup(data)
    isolated(data["test"], data["controls"])
    pairs(data["pair"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = load()
    if args.check:
        from contextlib import redirect_stdout
        from io import StringIO
        with redirect_stdout(StringIO()):
            report(data)
        print("Verified ten recordings, matched inputs and generated all tables.")
    else:
        report(data)
