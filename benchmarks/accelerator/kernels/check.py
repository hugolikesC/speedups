"""Self-contained smoke test with temporary stand-ins and a synthetic counter."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
from itertools import count
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit
import driver
import engines
import protocol as p
import tables
from audit import require


def must_fail(fn, *args):
    try:
        fn(*args)
    except audit.Fault:
        return
    raise AssertionError("corrupt evidence accepted")


def inspect_panel(panel, jobs, expected_jobs):
    require(len(panel) == len(jobs) == expected_jobs, "panel size")
    require({job.mode for job, _ in jobs} == set(engines.MODES), "four modes")
    for job, answer in jobs:
        require(job.k is None or 0 < job.k <= min(len(row) for row, _ in job.frames), "bad k")
        require(all(type(x) is int for items, _ in job.frames for x in items), "keys")
        require(all(not changes or (job.initial is not None and changes.keys() <= job.initial.keys())
                    for _, changes in job.frames), "fields")
        for fn in engines.Direct, engines.Bounded:
            audit.invoke(fn, job, answer)


def mocks(base):
    for code in "ABCDEFGHIJK":
        (base/code).mkdir(parents=True)
        src = "from engines import Direct as make\n"
        if code in "BDF":
            src = "from engines import Bounded as make\n"
        if code == "H":
            src = ("from engines import Bounded\n"
                   "def make(*args):\n    return Bounded(*args[:-1], 1000)\n")
        if code == "I":
            src = ("from engines import Direct\nclass make(Direct):\n"
                   "    def apply(self, items, changes):\n        return (False,) * len(items)\n")
        if code == "J":
            src = "raise RuntimeError('mock')\n"
        if code == "K":
            src = "raise KeyboardInterrupt  # explicitly excluded\n"
        (base/code/"kernel.py").write_text(src, encoding="utf-8")


def compact_cases(original):
    cache = {}

    def cases(selection=None):
        key = tuple(selection["seeds"]) if selection else ()
        if key not in cache:
            panel, jobs = original(selection)
            inspect_panel(panel, jobs, 40 if selection else 12)
            tiny = [job._replace(k=None if job.k is None else 1,
                                 frames=tuple((xs[:5], changes) for xs, changes in job.frames[:2]))
                    for job, _ in jobs]
            # Run the full evidence protocol over small substitutes.
            if selection:
                import confirmation
                with patch.object(confirmation, "jobs", lambda seeds: tiny):
                    trial = original(selection)
            else:
                with patch.object(p.development, "jobs", lambda: tiny):
                    trial = original()
            cache[key] = panel, trial
        return cache[key][1]

    return cases, cache


def render(dev):
    report = StringIO()
    args = ["--development"] if dev else []
    with redirect_stdout(report):
        tables.main(args)
    text = report.getvalue()
    require(("Fresh confirmation" in text) != dev and "wrong reply" in text, "report")
    saved = p.HERE/("DEVELOPMENT.md" if dev else "RESULTS.md")
    saved.write_bytes(text.encode("utf-8"))
    tables.main([*args, "--check", str(saved)])


def smoke(root):
    entries = root/"entries"
    mocks(entries)
    command = driver.main
    command(["--freeze", "--reject", "K=excluded by review"])
    lock = p.locked(entries)
    if sys.version_info[:2] != (3, 13):
        p.commit(root/"admission.json", p.preflight(lock, entries))
    command(["--check"])
    eligible = p.registered(lock)
    require([r["status"] for c, r in eligible["entries"].items() if c in "HIJKL"]
            == ["failed", "failed", "failed", "excluded", "missing"], "preserve rejections")
    require("reuse beyond" in eligible["entries"]["H"]["reason"], "capacity witness")
    versions = [dict(python=v+".0", os="Darwin", machine="arm64", hash_seed=p.SEED)
                for v in p.BUILDS]
    for phase in ("dev", "confirm"):
        outputs = []
        for runtime in versions:
            tag = runtime["python"].rsplit(".", 1)[0].replace(".", "")
            name = str(root/(phase+tag+".json"))
            outputs.append(name)
            with patch.object(driver, "runtime", lambda: runtime):
                if phase == "dev":
                    chunks = []
                    for i in range(1, 10):
                        path = str(root/f"{i}-{tag}.json")
                        command(["--measure", phase, "--batch", f"{i}/9", "--out", path])
                        chunks.append(path)
                    command(["--join", *reversed(chunks), "--out", name])
                    command(["--verify", *chunks])
                else:
                    command(["--measure", phase, "--out", name])
        if phase == "dev":
            command(["--select"])
            dev, chosen = p.decision(lock, eligible)
            require(chosen["codes"] == list("ABCDEF"), "order tie break")
            bad = deepcopy(dev[0])
            wrong = bad["entries"]["A"]["jobs"]["map/repeat"]
            wrong["ns"][1][0][0] += 1
            must_fail(p.validate, bad, lock, eligible, None)
            bad["parts"] = {}
            wrong["ns"][1][0][1] = True
            must_fail(p.validate, bad, lock, eligible, None)
            wrong["ns"][1][0][1] = 1
            wrong["order"].reverse()
            must_fail(p.validate, bad, lock, eligible, None)
            revised = deepcopy(dev)
            for build in revised:
                for job, row in build["entries"]["G"]["jobs"].items():
                    if job.startswith("map/"):
                        for order, sample in zip(row["order"], row["ns"]):
                            sample[order.index("2")] = [20, 15]
            require(p.choose(revised)["champions"]["map"] == "G", "new champion")
            must_fail(command, ["--measure", "dev", "--out", str(root/"late.json")])
        command(["--verify", *outputs])
        command(["--replay", *outputs])
        render(phase == "dev")
    target = entries/"A"/"kernel.py"
    target.write_bytes(target.read_bytes()+b"\n")
    must_fail(p.locked, entries)


def main():
    cases, seen = compact_cases(p.cases)
    for control in engines.Direct, engines.Bounded:
        audit.exercise(control)
    with TemporaryDirectory(dir=p.HERE) as folder:
        root = Path(folder)
        for name in p.SOURCES:
            shutil.copyfile(p.HERE/name, root/name)
        with (patch.object(p, "HERE", root), patch.object(p, "cases", cases),
              patch.object(driver, "perf_counter_ns", count(10, 17).__next__),
              redirect_stdout(StringIO()), redirect_stderr(StringIO())):
            smoke(root)
    require(len(seen) == 2, "two panels")
    for seeds, (data, _) in seen.items():
        print("confirmation" if seeds else "development", len(data), "jobs",
              sum(row["inputs"] for row in data.values()), "positions", p.mark(data))
    print("Mock freeze, admission, batch join, selection, replay, reports and negative tests passed.")


if __name__ == "__main__":
    main()
