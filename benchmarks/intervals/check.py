"""Check the comparison driver on temporary toy programs and scripted clock ticks."""

from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count, permutations
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import compare as c
from compare import bulk, e, t
import test_bulk as toy


def cli(*args):
    with patch.object(sys, "argv", ["compare.py", *map(str, args)]), \
            redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()):
        c.main()
        return out.getvalue()


def balance():
    for i in range(40):
        warm, *rows = c.orders(f"mock/{i}")
        t.need(warm == list(c.METHODS) and len(rows) == 8, "warmup or rounds")
        for start in (0, 4):
            block = rows[start:start+4]
            for column in zip(*block, strict=True):
                t.need(set(column) == set(c.METHODS), "position imbalance")
            pairs = [pair for row in block for pair in zip(row, row[1:])]
            t.need(Counter(pairs) == Counter(permutations(c.METHODS, 2)), "neighbor imbalance")


def synthetic_prior(study, held):
    study.freeze(held)
    env = dict(python="3.13.0", os="Mock", machine="mock", hash_seed=t.HASH_SEED)
    for stage in bulk.SEEDS:
        with patch.object(bulk, "perf_counter_ns", count(10, 2).__next__), \
                patch.object(e, "platform_info", lambda: env), redirect_stderr(StringIO()):
            data = bulk.measure(study, stage)
        t.save(study.folder / c.suffix(stage, "3.13"), data)
        other = deepcopy(e.unseal(data))
        other["runtime"]["python"] = "3.15.0"
        t.save(study.folder / c.suffix(stage, "3.15"), e.seal(other))
        if stage == "development":
            pick = bulk.choice(study, data)
            t.need(pick["method"] == study.designs[0], "lost exact tie")
            t.save(study.folder / "choice.json", pick)
            for app in study.apps:
                shutil.copytree(held / app, study.folder / app)


def negative(data):
    for kind in ("pin", "order", "clock", "digest", "control", "choice"):
        record = deepcopy(e.unseal(data))
        group = record["groups"]["sets"]
        row = group["cases"][group["reference"]["sequence"][0]]
        if kind == "pin":
            record["sources"]["interval.py"] = "-" * 64
        elif kind == "order":
            row["order"][2].reverse()
        elif kind == "clock":
            row["warmup_ns"]["Basic"][1] = True
        elif kind == "digest":
            row["input"] = "0" * 64
        elif kind == "control":
            del row["ns"]["Direct"]
        else:
            group["reference"]["choice"]["method"] = "other"
        toy.reject(c.verify, e.seal(record))


def sandbox(area):
    held = area.parent / "held"
    for study in c.studies():
        toy.prepare(study, held)
    shutil.copy(HERE.parent / "test_bulk.py", area.parent)
    for f in c.FILES:
        if not f.startswith("../") and f not in ("interval.py", "adapters.py"):
            shutil.copy(HERE / f, area / f)
    (area / "interval.py").write_text(toy.ENGINE)
    (area / "adapters.py").write_text("from interval import Toy\n"
                                      "def make(study, spec): return Toy(spec)\n")
    cli("--audit")
    cli("--freeze")
    toy.reject(cli, "--freeze")
    t.need(cli("--check", "development").count("12 streams passed") == 3, "pre-choice check")
    toy.reject(cli, "--check", "test")
    for study in c.studies():
        synthetic_prior(study, held)
    files = []
    for stage, n in (("development", 36), ("test", 66)):
        for version in c.VERSIONS:
            path = area / c.suffix(stage, version)
            files.append(path)
            ticks = count(100, 7)
            env = dict(python=version + ".0", os="Mock", machine="mock", hash_seed=t.HASH_SEED)
            with patch.object(bulk, "perf_counter_ns", ticks.__next__), \
                    patch.object(e, "platform_info", lambda: env):
                cli("--measure", stage, "--out", path)
            t.need(next(ticks) == 100 + n*9*4*3*7, "wrong observation count")
            toy.reject(cli, "--measure", stage, "--out", path)
    cli("--verify", *files)
    cli("--replay", files[0], files[-1])
    t.need(cli("--report").count("| All | Direct |") == 8, "missing aggregate")
    data = t.read(files[0])
    negative(data)
    group = data["record"]["groups"]["sets"]
    row = group["cases"][group["reference"]["sequence"][0]]
    row["ns"]["Direct"] = [[10, 5]] * 8
    edited = e.seal(data["record"])
    c.verify(edited)
    tables = t.module(area, "tables.py")
    t.need(tables.stats([row], "Direct", 0)[-3:] == (0, 0, 1), "strict loss")
    with redirect_stdout(StringIO()) as out:
        tables.render([edited])
    t.need("Direct 0.7143" in out.getvalue(), "missing loss detail")
    (area / "interval.py").write_text("changed")
    toy.reject(c.frozen)


def main():
    def no_clock():
        raise AssertionError("unexpected clock")

    balance()
    with TemporaryDirectory() as tmp:
        area = Path(tmp) / "intervals"
        area.mkdir()
        with patch.object(c, "HERE", area), patch.object(sys, "path", [str(area), *sys.path]), \
                patch.dict(sys.modules), patch.object(bulk, "perf_counter_ns", no_clock), \
                patch.object(c.gc, "collect", lambda *args: 0):
            sys.modules.pop("interval", None)
            sandbox(area)
    print("Mock development, transfer, source checks, replay, balance and reports passed.")


if __name__ == "__main__":
    main()
