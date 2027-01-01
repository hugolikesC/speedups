"""Build separate readers and reconstruct the panels for the count study."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
EARLIER = BASE / "small-spans"
sys.path[:0] = [str(HERE), str(EARLIER)]
import sample
import wider

NAMES = sample.NAMES
PANELS = ("Development", "Additional", "Other shapes")
EXTRA = {"Original": "applications", "Older transfer": "transfer", "Further": "further",
         "Broader": "broader/applications", "Powers": "power-sums/applications"}
SHAPES = {"Relative": "range-lengths/applications", "Near": "plain-sums/applications",
          "Distant": "plain-sums/applications"}
GROUPS = {**wider.SETS, **EXTRA, **SHAPES}
PANEL = {g: PANELS[i] for i, groups in enumerate((wider.SETS, EXTRA, SHAPES)) for g in groups}
SEEDS = (45751399, 92820307)
SIZES = (8, 4096)
PREVIOUS = EARLIER / "measurements" / "wider-313-1.jsonl"
CONTROL = "_normal"
TRIAL = "_single"


def library():
    yield from sample.sources(False)
    for name in ("_rounded_check.py", "_piecewise_check.py", "_paired_check.py", "_grid_check.py"):
        yield name, sample.ROOT / "speedups" / name


def readers(root):
    """Make the same one-file change for in-process and launch tests."""
    for package in (CONTROL, TRIAL):
        directory = root / package / "speedups"
        directory.mkdir(parents=True)
        (directory.parent / "__init__.py").write_bytes(b"")
        for name, path in library():
            data = path.read_bytes()
            if package == TRIAL and name == "loops.py":
                original = b"if args is not None and _short(function, args, kwargs):"
                replacement = (b"if args is not None and (_short(function, args, kwargs) or "
                               b"_small_count(function, args, kwargs)):")
                assert data.count(original) == 1
                data = data.replace(original, replacement) + b"\n\n" + (HERE / "count.py").read_bytes()
            (directory / name).write_bytes(data)
    sys.path.insert(0, str(root))
    from _normal.speedups import accelerator as old, loops as release
    from _single.speedups import accelerator as new, loops as trial
    assert Path(old.__file__).resolve().parents[2] == root.resolve()
    assert Path(new.__file__).resolve().parents[2] == root.resolve()
    return old.Accelerator, new.Accelerator, release, trial


def fingerprint():
    paths = [PREVIOUS, HERE / "count.py", HERE / "cohort.py", HERE / "timing.py",
             EARLIER / "sample.py", EARLIER / "wider.py"]
    return {str(p.relative_to(sample.ROOT)): sha256(p.read_bytes()).hexdigest()
            for p in paths + [f for _, f in library()]}


def members():
    chosen = []
    records = PREVIOUS.read_bytes().splitlines()[1:]
    for (group, key, n, order), line in zip(wider.plan(1), records, strict=True):
        tag, (state, hit), times = json.loads(line)
        assert (group, key, n) == (tag[0], tag[1], tag[3]) and len(times) == len(order)
        if n != 8 or state != "plan" or hit:
            continue
        path = BASE / GROUPS[group] / key / "workload.py"
        assert sha256(path.read_bytes()).hexdigest() == tag[4]
        module = ast.parse(path.read_bytes())
        fn, = [x for x in module.body if isinstance(x, ast.FunctionDef) and x.name == "total"]
        calls = [x for x in ast.walk(fn) if isinstance(x, ast.Call)
                 and isinstance(x.func, ast.Name) and x.func.id == "range"]
        if len(calls) == 1 and len(calls[0].args) == 1 and isinstance(calls[0].args[0], ast.Name):
            chosen.append((group, key))
    assert len(set(chosen)) == len(chosen) == 31
    return sorted(chosen)


def action(loops, fn, args):
    names = fn.__code__.co_names
    if "range" not in names or set(names).difference(("range", "sum", "len", "divmod", "min")):
        return "other"
    if loops._short(fn, args, {}):
        return "small"
    return "plan"


def task(engines, turn, group, key, n):
    Old, New, release, trial = engines
    path = BASE / GROUPS[group] / key / "workload.py"
    app = runpy.run_path(str(path))
    f = app["total"]
    seed = SEEDS[turn-1] + NAMES.index(key)
    if group in ("Original", "Older transfer", "Further", "Expressions"):
        extra = (4 if n == 8 else 17,)
    elif group in ("Near", "Distant"):
        extra = (group == "Distant",)
    else:
        extra = ()
    args = app["generate"](seed, n, *extra)
    data = wider.encode(args)
    assert type(args) is tuple and args == tuple(json.loads(data))
    state = action(release, f, args)
    short = state == "plan" and trial._small_count(f, args, {})
    method = release.loop_method(f, *args)
    assert not short or method == "original", (group, key, n, args)
    assert trial.loop_method(f, *args) == method
    want = f(*args)
    assert type(want) is int and data == wider.encode(args)
    assert Old(verify=True).run_loop(f, *args) == want and data == wider.encode(args)
    assert New(verify=True).run_loop(f, *args) == want and data == wider.encode(args)
    tag = [group, key, n, seed, sha256(path.read_bytes()).hexdigest(),
           sha256(data).hexdigest(), method, str(want)]
    return tag, [state, short], path.parent, f, args, data, want
