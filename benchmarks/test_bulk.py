"""Temporary mock studies and deterministic clock triples. Never time a real method."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import bulk_trials as b
from bulk_trials import e, t


ENGINE = """
class Toy:
    def __init__(self, spec):
        self.spec = spec

    def apply(self, request):
        if type(self.spec[0]) is int:
            return tuple((None,None) if a==z else (0,a) for a,z in request)
        if type(self.spec[1]) is int:
            return (0,1)
        return request[0], 0

make = Whole = Basic = special = Toy
"""

SAMPLES = {
    "sets": "(((0,)*2048,2), [()]*63+[((0,seed%23+1),)])",
    "runs": "((((0,),(1,)),((0,),(0,))), [(0,((0,0),(0,2000+seed%11)))]*63+[(1,())])",
    "lookups": "((0,)*2048, [((0,2000+seed%17),(0,0))]*64)",
}
REFERENCES = {
    "sets": "[(0,1)]*64",
    "runs": "[(r[0],0) for r in sample[1]]",
    "lookups": "[((0,0),(None,None))]*64",
}


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, FileExistsError, FileNotFoundError, KeyError, SystemExit):
        return
    raise AssertionError("bad control accepted")


def prepare(study, held):
    for path in study.common:
        dest = study.folder / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if path.startswith("../"):
            shutil.copy(HERE / dest.name, dest)
        else:
            content = {
                "PLAN.md": "Mock only",
                "development.py": "def cases(seed): return {'dev-'+str(i): " +
                                  SAMPLES[study.name] + " for i in range(6)}",
                "analysis.py": "def describe(sample): return {'rows':len(sample[1])}",
                "validate.py": "def validate(sample): return " + REFERENCES[study.name],
                "audit.py": "def exercise(make): return make((0,)).apply(((0,1),)) == ((0,0),)",
            }.get(dest.name, ENGINE)
            dest.write_text(content)
    for app in study.apps:
        p = held / app / "workload.py"
        p.parent.mkdir(parents=True)
        p.write_text(ENGINE + "def cases(seed): return {'toy-case':" + SAMPLES[study.name] + "}")


def trial(name, root):
    study, held = b.Study(name, root), root / "private"
    prepare(study, held)

    def cli(*args):
        with patch.object(b, "Study", lambda key: study), \
                patch.object(sys, "argv", ["bulk_trials.py", name, *map(str, args)]), \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()):
            b.main()
            return out.getvalue()

    cli("--audit")
    cli("--freeze", "--held-directory", held)
    reject(cli, "--freeze", "--held-directory", held)
    pins = t.read(study.manifest)
    t.need(all(k in pins for k in study.held) and b"private" not in t.wire(pins), "private paths")
    cli("--check", "development")
    reject(cli, "--check", "test")
    pick_file = study.folder / "choice.json"
    files = []
    for stage, n in (("development", 12), ("test", 22)):
        file = study.folder / (stage + "-313.json")
        ticks = count(100, 7)
        env = dict(python="3.13.0", machine="mock", os="Mock", hash_seed=t.HASH_SEED)
        with patch.object(b, "perf_counter_ns", ticks.__next__), \
                patch.object(e, "platform_info", lambda: env), patch.object(b.gc, "collect", lambda *a: 0):
            cli("--measure", stage, "--out", file)
        t.need(next(ticks) == 100 + 7 * n * 9 * 8 * 3, "sample count")
        reject(cli, "--measure", stage, "--out", file)
        raw = t.read(file)
        other = deepcopy(e.unseal(raw))
        other["runtime"]["python"] = "3.15.0"
        first = other["cases"][other["sequence"][0]]
        first["ns"]["Whole"] = [[13, 6] for _ in range(8)]
        alt = study.folder / (stage + "-315.json")
        t.save(alt, e.seal(other))
        files.extend((file, alt))
        if stage == "development":
            reject(cli, "--choose", alt, "--out", pick_file)
            cli("--choose", file, "--out", pick_file)
            pick = t.read(pick_file)
            t.need(pick["method"] == study.designs[0] and
                   set(pick["products"].values()) == {28**12}, "exact tie break")
            # A single large cost makes the second engine lose on sums,
            # yet its product is the smallest by a wide margin.
            variant = deepcopy(e.unseal(raw))
            second = study.designs[1]
            for i, row in enumerate(variant["cases"].values()):
                row["ns"][second] = [[200 if i == 0 else 1, 1]] * 8
            t.need(b.choice(study, e.seal(variant))["method"] == second, "wrong objective")
            for app in study.apps:
                shutil.copytree(held / app, study.folder / app)
            bad = study.folder / study.held[0]
            source = bad.read_bytes()
            bad.write_bytes(source + b"\n")
            reject(cli, "--check", "test")
            bad.write_bytes(source)
    cli("--verify", *files)
    cli("--replay", files[0], files[-1])
    rendered = cli("--report")
    t.need("| Whole |" in rendered and "toy-case" in rendered, "loss table missing")
    if name == "sets":
        for change in ("seed", "clock", "order", "choice", "output"):
            data = deepcopy(e.unseal(raw))
            row = data["cases"][data["sequence"][0]]
            if change == "seed":
                data["seeds"].reverse()
            elif change == "clock":
                row["ns"]["Whole"][0][1] = True
            elif change == "order":
                row["order"][1].reverse()
            elif change == "choice":
                data["choice"]["method"] = study.designs[1]
            else:
                row["output"] = "0" * 64
            reject(b.verify, study, e.seal(data))


def main():
    class Disguised(int):
        pass

    for value in ([1], (True,), ((Disguised(1), None),)):
        reject(b.stamp, value)
    events = []

    class Life:
        def __init__(self, spec):
            events.append("make")

        def apply(self, request):
            events.append(request)
            return (request,)

        def __del__(self):
            events.append("release")

    def tick():
        events.append("tick")
        return len(events)

    with patch.object(b, "perf_counter_ns", tick):
        costs, held = b.timed(Life, (), [1, 2])
        t.need(events == ["tick", "make", 1, "tick", 2, "release", "tick"]
               and costs == [6, 3] and held == [(1,), (2,)], "wrong clock boundary")
    with patch.object(b, "perf_counter_ns", lambda: (_ for _ in ()).throw(AssertionError("clock"))):
        for name in b.GROUPS:
            with TemporaryDirectory() as tmp:
                trial(name, Path(tmp))
            print(name, "mock trial passed")


if __name__ == "__main__":
    main()
