"""Time 25 arithmetic implementations under the same Go reader and allocator."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import PIPE, run
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from problems import METHODS, SIZES, study

SCOPES = ("Arithmetic", "Checked")
FILES = HERE / "measurements"


def workloads():
    return [*study("initial"), *study("transfer")]


def key(row):
    return sha256(repr(row).encode("ascii")).hexdigest()


def order(turn):
    jobs = list(range(144))
    Random(77031).shuffle(jobs)
    return jobs[::-1] if turn == 2 else jobs


def plan(turn, i):
    entries = list(range(2 * len(METHODS)))
    if not turn:
        return entries
    rng = Random(513676 + i)
    seq = []
    for _ in range(9):
        block = entries.copy()
        rng.shuffle(block)
        seq.extend(block)
    return seq if turn == 1 else seq[::-1]


def measure(binary, turn, dest):
    jobs = workloads()
    assert len(jobs) == 144
    binary = binary.resolve(strict=True)
    prelude = dict(turn=turn, binary=sha256(binary.read_bytes()).hexdigest(),
                   machine=platform.machine(), system=platform.system(), python=platform.python_version())
    payload = []
    for i in order(turn):
        spec, expr, want = jobs[i]
        body = dict(Label=str(i), Problem=[spec[2], expr], Want=str(want), Plan=plan(turn, i))
        payload.append(json.dumps(body, separators=(",", ":")).encode("ascii") + b"\n")
    runmode = "time" if turn else "allocations"
    result = run([str(binary), runmode], input=b"".join(payload), stdout=PIPE, check=True, timeout=240)
    data = list(map(json.loads, result.stdout.splitlines()))
    assert data[0] == METHODS and data[-1] == 144 and len(data) == 146
    with dest.open("x", encoding="ascii") as f:
        print(json.dumps(prelude), file=f)
        for i, values in zip(order(turn), data[1:-1]):
            assert len(values) == len(plan(turn, i))
            print(json.dumps([i, jobs[i][0], key(jobs[i]), values], separators=(",", ":")), file=f)


def replay(turn, jobs):
    lines = (FILES / f"pass-{turn}.jsonl").read_bytes().splitlines()
    assert len(lines) == 145
    meta = json.loads(lines[0])
    assert meta["turn"] == turn and meta["system"] == "Darwin" and meta["machine"] == "arm64"
    assert meta["python"].startswith("3.15." if turn == 2 else "3.13.")
    assert len(bytes.fromhex(meta["binary"])) == 32
    table = {}
    for i, line in zip(order(turn), lines[1:]):
        j, spec, digest, values = json.loads(line)
        assert i == j and tuple(spec) == jobs[i][0] and digest == key(jobs[i])
        seq = plan(turn, i)
        assert len(values) == len(seq) == (450 if turn else 50)
        assert all(type(v) is int and v >= 0 for v in values)
        bins = [[] for _ in range(50)]
        for m, value in zip(seq, values):
            bins[m].append(value)
        times = [median(v) for v in bins]
        assert not turn or min(times) > 0
        table[i] = {scope: dict(zip(METHODS, times[25*k:25*k+25])) for k, scope in enumerate(SCOPES)}
    assert len(table) == 144
    return meta["binary"], [table[i] for i in range(144)]


def total(rows, key):
    return sum(v[key] for v in rows)


def stats(rows, key):
    ratios = [v["Original"] / v[key] for v in rows]
    wins = sum(r > 1 for r in ratios)
    ties = ratios.count(1)
    return total(rows, "Original") / total(rows, key), wins, ties, len(rows)-wins-ties, min(ratios), max(ratios)


def report():
    jobs = workloads()
    assert len(jobs) == 144
    runs = [replay(turn, jobs) for turn in range(3)]
    assert len({digest for digest, _ in runs}) == 1
    assert order(1) == order(2)[::-1] and all(plan(1, i) == plan(2, i)[::-1] for i in order(1))
    def group(turn, scope="Checked", family="transfer", length=None):
        return [row[scope] for ((origin, _, n, _), _, _), row in zip(jobs, runs[turn][1])
                if origin == family and (length is None or n == length)]
    primary = group(1, family="initial")
    ranked = sorted(METHODS[1:], key=lambda k: (total(primary, k), k))
    winner = ranked[0]
    def gains(scope):
        return " and ".join(f"{stats(group(t, scope), winner)[0]:.3f}×" for t in (1, 2))
    passed = all(stats(group(t), winner)[0] >= 1.10 and
                 min(stats(group(t, length=n), winner)[0] for n in SIZES) >= 1 / 1.10 for t in (1, 2))
    answer = "met" if passed else "missed"
    text = [
        "# Exact arithmetic with and without the reader", "",
        "[Selection rule](PLAN.md) · [Method](README.md) · [First pass](measurements/pass-1.jsonl) · "
        "[Reverse pass](measurements/pass-2.jsonl) · [Allocations](measurements/pass-0.jsonl)", "",
        f"[{winner}](solvers/fast_{winner}.go) had the smallest total checked time among the candidates on the initial applications in pass one. "
        f"On 72 transfer jobs the original took {gains('Arithmetic')} as long for the arithmetic alone and {gains('Checked')} as long starting from JSON bytes. "
        f"The selected method {answer} the planned threshold for further integration.", "",
        "Each factor divides the original sum of per-job medians by the candidate sum. A value above one favors the candidate. "
        "Wins and losses refer to individual job medians. Times are sums in microseconds. Arithmetic starts with a validated tree and the parser’s cuts. "
        "Checked starts with in-memory JSON and includes decoding, validation, finding cuts and computation.", "",
        "## One choice on the transfer applications", "",
        "| Pass | Scope | Positions | Jobs | Original µs | Selected µs | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for turn in (1, 2):
        for scope in SCOPES:
            for n in (None, *SIZES):
                rows = group(turn, scope, length=n)
                r, w, t, l, low, hi = stats(rows, winner)
                text.append(f"| {turn} | {scope} | {n or 'All'} | {len(rows)} | {total(rows, 'Original')/1000:.3f} | "
                            f"{total(rows, winner)/1000:.3f} | {r:.3f}× | {w} | {t} | {l} | {low:.3f}× | {hi:.3f}× |")
    text.extend(["", "## Every method in initial selection order", "",
                 "The first four columns of times cover 72 checked jobs each. The next two ratios are for arithmetic alone on the transfer set. "
                 "The last two columns give the mean heap allocations per transfer call in a separate run.", "",
                 "| Method | Initial 1 µs | Initial 2 µs | Transfer 1 µs | Transfer 2 µs | Arithmetic 1 | Arithmetic 2 | Arithmetic allocs | Checked allocs |",
                 "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for name in [*ranked, "Original"]:
        ms = [f"{total(group(t, family=f), name)/1000:.3f}" for f in ("initial", "transfer") for t in (1, 2)]
        r = [f"{stats(group(t, 'Arithmetic'), name)[0]:.3f}×" for t in (1, 2)]
        allocs = [f"{total(group(0, scope), name)/72:.1f}" for scope in SCOPES]
        title = "[Original](../main.go)" if name == "Original" else f"[{name}](solvers/fast_{name}.go)"
        text.append("| " + " | ".join([title, *ms, *r, *allocs]) + " |")
    text.extend(["", "All 129,600 timed calls returned exact answers. Each job used nine shuffled blocks of 25 methods in two scopes. "
                 "The second pass reversed both orders. Both runs used one Go test binary on an Apple Silicon Mac. "
                 "The clock excludes process startup, file access, input generation, formatting and answer checks. Allocation counts use a separate process. "
                 "A fresh executable launch can have different costs."])
    return "\n".join(text) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("verify", "report", "measure"))
    p.add_argument("--binary", type=Path)
    p.add_argument("--turn", type=int, choices=(0, 1, 2))
    p.add_argument("--dest", type=Path)
    a = p.parse_args()
    if a.mode == "measure":
        if not a.binary or a.turn is None or not a.dest:
            p.error("supply --binary, --turn and --dest")
        measure(a.binary, a.turn, a.dest)
    elif a.mode == "verify":
        assert report().encode() == (HERE / "RESULTS.md").read_bytes()
        print("Verified all 129,600 calls and associated allocation results")
    else:
        print(report(), end="")
