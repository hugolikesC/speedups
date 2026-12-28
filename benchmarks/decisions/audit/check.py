"""Self-test the audit using temporary doubles only. Never load the study policies."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit as a
import exercise as e
import probes as p


def check(ok):
    if not ok:
        raise AssertionError("audit self-test failed")


def cmp_method(op):
    def compare(self, bound):
        check(type(bound) is int)
        obj = object.__getattribute__
        object.__setattr__(self, "n", obj(self, "n") + 1)
        return op(obj(self, "x"), bound)
    return compare


class Witness:
    """An independent live count. The test setting permits no other operations."""
    __slots__ = ("x", "n")
    __getattribute__ = __setattr__ = __int__ = __bool__ = __index__ = __hash__ = p.forbidden
    __lt__, __le__, __eq__, __ne__, __gt__, __ge__ = map(cmp_method, p.OPS)

    def __init__(self, x):
        object.__setattr__(self, "x", x)
        object.__setattr__(self, "n", 0)


def check_inputs():
    for name, cases in p.programs():
        for label, solve, xs in cases:
            check(type(xs) is tuple and 96 <= len(xs) <= 384)
            for x in xs:
                check(type(x) is int and 0 <= x <= p.MAX)
                arg = Witness(x)
                expected, n = solve(x)
                got, k = solve(arg)
                check(e.same(got, expected) and k == n == object.__getattribute__(arg, "n"))
                if name == "isolated":
                    check(type(got) is bool)


def check_counters():
    def traced(solve):
        solve(0)
        return lambda x: solve(Witness(x))

    groups, reference = e.prepare()
    result = e.audit(traced, groups)
    check(not result["issues"])
    for label, values in result["costs"].items():
        row = reference[label]
        check(values["calls"] == row["queries"] + row["streams"])
        check(values["setup"] == row["streams"])
        check(values["traced"] == row["queries"] and values["traced_checks"] == row["checks"])
        check("extra-calls" in e.cautions(values, row))

    shared = []

    def global_engine(solve):
        shared[:] = [solve]
        return lambda x: shared[0](x)

    interleaved = {"interleaved": groups["interleaved"]}
    issue = e.audit(global_engine, interleaved)["issues"]["interleaved"]
    check(issue["case"] == "first" and issue["index"] == 0)

    def retain(solve):
        saved = [solve]
        shared.append(saved)

        def run(x):
            saved[1:] = [solve(x)]
            return saved[1]
        return run

    only = {"capacity": groups["capacity"]}
    stats = e.audit(retain, only)["costs"]["capacity"]
    check(stats["end_live"] == stats["released_live"] == 1 and stats["solver_live"])
    check("live-after-release" in e.cautions(stats, reference["capacity"]))
    shared.clear()


def rejected(fn):
    try:
        fn()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("missing rejection")


def cli(*args):
    with redirect_stdout(StringIO()):
        return a.main(list(map(str, args)))


def mock(root):
    # Every path points inside the synthetic checkout, including the missing one.
    direct = "def make(solve): return solve\n"
    cache = "from functools import lru_cache\nmake = lru_cache(maxsize=128)\n"
    files = {
        "B": cache,
        "C": cache.replace("128", "129"),
        "D": "def make(solve): return lambda x: int(solve(x))\n",
        "E": "def make(solve): return lambda x: solve(x) or None\n",
        "F": "def make(solve): return 3\n",
        "G": "def make(solve):\n try: solve(-1)\n except ValueError: pass\n return solve\n",
        "H": "raise ImportError\n",
        "I": "def make(solve):\n def call(x):\n  v = solve(x)\n  bool(v)\n  return v\n return call\n",
    }
    for label in a.SLOTS:
        directory = a.POLICIES / label
        directory.mkdir(parents=True)
        if label != "Z":
            (directory / "policy.py").write_text(files.get(label, direct), encoding="ascii")
    out = root / "roster.json"
    check(cli("--all", "--out", out, "--details") == 1)
    rows = a.read(out)["rows"]
    check(len(rows) == 27 and rows["Z"] == {"load": "missing"} and rows["H"] == {"load": "ImportError"})
    check(not rows["AA"]["issues"] and not rows["B"]["issues"])
    check(rows["B"]["costs"]["capacity"]["end_live"] == 128)
    issue = rows["C"]["issues"]["capacity"]
    check(issue["reason"] == "answer-limit" and issue["index"] == 128 and issue["retained"] == 129)
    check(rows["D"]["issues"]["isolated"]["reason"] == "mismatch")
    check(rows["E"]["issues"]["opaque"]["reason"] == "mismatch")
    check(rows["I"]["issues"]["opaque"]["exception"] == "OpaqueUse")
    check(rows["F"]["issues"]["cheap"]["reason"] == "factory-result")
    check(rows["G"]["issues"]["cheap"]["reason"] == "invalid-solver-setting")
    check(cli("--all", "--verify", out) == 0)
    rejected(lambda: cli("--all", "--out", out))

    source = root / "sample.py"
    source.write_text(cache, encoding="ascii")
    path = root / "single.json"
    check(cli("--candidate", source, "--out", path) == 0)
    check(cli("--candidate", source, "--replay", path) == 0)
    source.write_text(direct, encoding="ascii")
    rejected(lambda: cli("--candidate", source, "--verify", path))
    source.write_text(cache, encoding="ascii")
    body = a.read(path)
    body["rows"]["Candidate"]["costs"]["hot"]["calls"] = -1
    path.write_bytes(e.wire(dict(record=body, sha256=e.digest(body))) + b"\n")
    rejected(lambda: cli("--candidate", source, "--verify", path))
    path.write_bytes(path.read_bytes().replace(b'"calls":-1', b'"calls":10'))
    rejected(lambda: cli("--candidate", source, "--verify", path))


def main():
    check_inputs()
    check_counters()
    old = a.POLICIES
    with TemporaryDirectory() as tmp:
        try:
            a.POLICIES = Path(tmp) / "fake"
            mock(Path(tmp))
        finally:
            a.POLICIES = old
    print("PASS independent counts, mock 27-slot roster, single-policy replay, negative controls")


if __name__ == "__main__":
    main()
