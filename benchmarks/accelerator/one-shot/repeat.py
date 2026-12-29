"""Repeat the frozen launch schedule with the control builds in reverse order."""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import driver as d
import tables

ORIGINAL = ["b24a81b1c5f5dd9aeee343f48dada0857d7468c844646fdacca3d836d1e17352",
            "ad26253f2e9d4e428208ea355cdd32aff14bef54825d7c6e05475ff5b986229e"]


def state():
    reg, details, probes, runs = d.archive()
    d.need([d.digest(d.raw(ROOT / ("py"+b+".json"))) for b in d.BUILDS] == ORIGINAL,
           "original results changed")
    files = {name: d.digest(d.raw(ROOT / name)) for name in ("repeat.py", "REPEAT-PLAN.md")}
    extra = dict(original=ORIGINAL, sources=files, nice=0, block_order=["315", "313"])
    return reg, details, probes, extra


def header(data, build):
    reg, details, probes, extra = data
    if build == "313":
        prior = read(data, "315")
        extra = dict(extra, previous=d.key(prior))
    return dict(d.meta(reg, details, build, probes), repeat=extra)


def read(data, build):
    r = d.read("repeat"+build+".json")
    d.check(r, header(data, build), data[0], build)
    return r


def run(args):
    b = "%d%d" % sys.version_info[:2]
    d.need(b in d.BUILDS and args.zip and args.binary and args.modules, "missing build or inputs")
    name = "repeat"+b+".json"
    d.need(not (ROOT / name).exists(), "result already recorded")
    data = state()
    hdr = header(data, b)
    reg, details = data[:2]
    binary = args.binary.absolute()
    site = args.modules.resolve()
    z = args.zip.absolute()
    d.verify_exe(binary, details)
    d.v.setup(b, site, False)
    with TemporaryDirectory() as temp:
        folder = Path(temp) / "Speedups Galaxy"
        other = Path(temp) / "Separate"
        expected, manifest = d.v.prepare(z, folder)
        stats, _, expected["Separate"], extra = d.secondary(other)
        d.need(stats == reg["tasks"]["Separate"] and d.key(extra) == reg["inputs"], "panel drift")
        sources = dict(Folder=folder, Home=folder, Zip=z, Separate=other)

        def call(task, arm):
            cmd = d.command(arm, task, sources[task], site, binary)
            return d.execute(cmd, expected[task], perf_counter_ns)

        def intact():
            d.need(os.getpriority(os.PRIO_PROCESS, 0) == 0, "use normal scheduling priority")
            d.v.inputs_ok(folder, manifest, z)
            d.need({p.relative_to(other).as_posix(): d.digest(d.raw(p)) for p in
                    other.rglob("*.md")} == extra, "input changed")

        intact()
        result = d.collect(hdr, b, False, call)
        intact()
    d.check(result, hdr, reg, b)
    d.v.setup(b, site, False)
    d.verify_exe(binary, details)
    d.need(d.wire(state()) == d.wire(data) and d.wire(header(data, b)) == d.wire(hdr), "changed data")
    d.put(name, result)


def report():
    data = state()
    runs = [read(data, b) for b in d.BUILDS]
    original = tables.render(data[0], data[1], runs)
    lead = ("# Process launch at normal priority, second session\n\n"
            "This [repeat](REPEAT-PLAN.md) uses the downloaded binary with identical bytes. "
            "The Python 3.15 block ran first. The tables keep Python 3.13 first for comparison "
            "with the [original study](RESULTS.md). The one-time build cost below comes from "
            "the original build. No rebuild is charged to these launches.\n\n")
    return (lead + original.split("\n\n", 1)[1]).encode(), d.outcome(runs)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("run", "verify", "render"))
    for field in ("--binary", "--zip", "--modules"):
        p.add_argument(field, type=Path)
    args = p.parse_args()
    if args.action == "run":
        run(args)
        return
    text, outcome = report()
    path = ROOT / "REPEAT.md"
    if args.action == "render":
        with path.open("xb") as f:
            f.write(text)
    d.need(d.raw(path) == text, "table mismatch")
    print("Verified repeat", outcome)


if __name__ == "__main__":
    main()
