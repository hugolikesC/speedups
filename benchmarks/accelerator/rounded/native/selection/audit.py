"""Test a fixed size threshold on two previously untimed sets of applications."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
from shutil import copyfile
from statistics import median
from subprocess import run
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import corpus
from measure import digest
sys.path.insert(0, str(HERE.parents[2] / "first-command" / "combined"))
from applications import added

GROUPS = ("forms", "mixed")
NAMES = ("BO", "CI", "Choice")
SIZES = (8, 200000, 10**9, 10**15)
MODEL = corpus.model
BLOCKS = 11


def build(dest):
    source = (HERE.parent / "bench.go").read_text()
    left = source.index("var choices")
    right = source.index("type request")
    body = source[:left] + """func choose(n,a,b,d int64,c [10]int64) *big.Int {
        if n >= 1<<21 { return solveCI(n,a,b,d,c) }
        return solveBO(n,a,b,d,c)
    }
    var choices = []solver{solveBO,solveCI,choose}
    var names = []string{"BO","CI","Choice"}
    """ + source[right:]
    env = dict(os.environ, GOTOOLCHAIN="local", GOWORK="off", CGO_ENABLED="0", GOPROXY="off")
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        (tmp / "bench.go").write_text(body)
        for k in NAMES[:2]:
            name = f"solve_{k}.go"
            copyfile(HERE.parent / "solvers" / name, tmp / name)
        files = sorted(f.name for f in tmp.glob("*.go"))
        run(["go", "vet", *files], check=True, cwd=tmp, env=env)
        run(["go", "build", "-trimpath", "-buildvcs=false", "-o", str(dest.resolve()), *files],
            check=True, cwd=tmp, env=env)


def plans(turn):
    tasks = []
    for j, key in enumerate(MODEL.NAMES):
        form = MODEL.load("forms", key)
        extra = added(key)
        for n in SIZES:
            for group in GROUPS:
                if group == "forms":
                    seed = 519026+j
                    args = form.typed(form.generate(seed, n))
                else:
                    seed = 158134+j
                    args = extra.rounded(seed, n)
                MODEL.validate(*args)
                assert args[0] == n
                want = MODEL.oracle(*args)
                spec = [group, key, n, seed, digest(args, want)]
                rand = Random(561143+len(tasks))
                order = []
                for _ in range(BLOCKS):
                    block = list(range(3))
                    rand.shuffle(block)
                    order.extend(block)
                if turn == 2:
                    order.reverse()
                tasks.append((spec, order, corpus.request(f"{group}/{key}/{n}", args, want, order)))
    assert len(tasks) == 192
    return tasks if turn == 1 else tasks[::-1]


def record(binary, turn, dest):
    rows = plans(turn)
    commands = [raw for _, _, raw in rows]
    corpus.NAMES = NAMES
    results = corpus.checked(binary, "time", commands)
    with dest.open("x", encoding="ascii") as f:
        print(json.dumps([turn, list(NAMES), sha256(binary.read_bytes()).hexdigest()]), file=f)
        for (spec, order, _), values in zip(rows, results, strict=True):
            assert len(order) == len(values) and min(values) >= 0
            print(json.dumps([spec, values], separators=(",", ":")), file=f)


def replay(turn):
    lines = (HERE / "measurements" / f"choice-{turn}.jsonl").read_bytes().splitlines()
    t, names, fp = json.loads(lines[0])
    assert t == turn and tuple(names) == NAMES and len(bytes.fromhex(fp)) == 32
    values = {}
    for line, (want, order, _) in zip(lines[1:], plans(turn), strict=True):
        spec, times = json.loads(line)
        assert spec == want and len(order) == len(times) and all(type(v) is int and v >= 0 for v in times)
        row = {name: median(v for k, v in zip(order, times) if k == j) for j, name in enumerate(names)}
        assert min(row.values()) > 0
        values[tuple(spec[:3])] = row
    assert len(values) == 192
    return fp, values


def stats(data, base, group=None, size=None):
    part = [r for (g, _, n), r in data.items() if (group is None or group == g) and (size is None or size == n)]
    left = sum(r[base] for r in part)/len(part)
    right = sum(r["Choice"] for r in part)/len(part)
    wins = sum(r[base] > r["Choice"] for r in part)
    ties = sum(r[base] == r["Choice"] for r in part)
    return len(part), left, right, left/right, wins, ties, len(part)-wins-ties


def report():
    entries = [replay(t) for t in (1, 2)]
    assert entries[0][0] == entries[1][0]
    passes = [data for _, data in entries]
    target = True
    for data in passes:
        for control in NAMES[:2]:
            _, a, b, *_ = stats(data, control)
            target &= b <= 0.92*a
        for n in SIZES[:2]:
            _, a, b, *_ = stats(data, "BO", size=n)
            target &= b <= 1.10*a
    lines = [
        "# Choosing a method using the length", "",
        "[Rule before timing](PLAN.md) · [Original comparison](../RESULTS.md) · [Timings](measurements)", "",
        ("Use the size choice. It met all adoption conditions." if target else
         "Keep BO. The size choice missed at least one adoption condition.") +
        " Choice runs BO below 2²¹ positions and CI at and above it. Every time includes one calculation on "
        "prepared numbers using a single Go scheduler processor on an Apple Silicon Mac. These times exclude startup, "
        "parsing and formatting. Each time is the mean of job medians across eleven shuffled blocks. "
        "A ratio above one favors the choice. The second pass reversed job and method order.", "",
        "| Pass | Set | Positions | Control | Jobs | Control ns | Choice ns | Ratio | Wins | Ties | Losses |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for t, data in enumerate(passes, 1):
        for g in (None, *GROUPS):
            for n in (None, *SIZES):
                for name in NAMES[:2]:
                    count, a, b, r, w, ties, losses = stats(data, name, g, n)
                    label = "All" if n is None else f"{n:,}"
                    lines.append(f"| {t} | {g or 'All'} | {label} | {name} | {count} | {a:.2f} | {b:.2f} | "
                                 f"{r:.3f}× | {w} | {ties} | {losses} |")
    lines.extend(["", "The two passes checked 12,672 answers. Equivalent routes on a given input may have "
                  "different times because of scheduling and the cost of the branch. This experiment used "
                  "forms and mixed jobs excluded from the earlier timing selection.", "",
                  "Run `python3 -IBS -bb audit.py verify` to reconstruct the tables. Use "
                  "`python3 -IBS -bb audit.py build --binary /path/to/choice` to build a new test binary. "
                  "For a new pass use `python3 -IBS -bb audit.py time --binary /path/to/choice --turn 1 --dest /path/to/fresh.jsonl` "
                  "and repeat with turn two and a new output file.", "",
                  f"Executable SHA-256 `{entries[0][0]}`."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("build", "time", "report", "verify"))
    p.add_argument("--binary", type=Path)
    p.add_argument("--turn", type=int, choices=(1, 2))
    p.add_argument("--dest", type=Path)
    args = p.parse_args()
    if args.mode == "build":
        build(args.binary)
    elif args.mode == "time":
        record(args.binary, args.turn, args.dest)
    elif args.mode == "report":
        print(report(), end="")
    else:
        assert report().encode("utf-8") == (HERE / "RESULTS.md").read_bytes()
        print("Verified the size choice on 192 jobs in both passes")
