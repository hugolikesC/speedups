"""Rebuild the numeric fixture from local public objects, or check it offline."""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload as w

FIXTURE_SHA = "5cb8a166df870feddf5e4d3e7b673a37e4969ae329f435206fd27b59dc5d228e"
TIP = "939ae55328d5d373cb7f65e5e14990fb50d3ddf1"
MODULES = ("adaptive", "batched", "bytepair", "fastrows", "fixed", "flight",
           "graph", "intervals", "queries", "race", "ranges", "snapshots",
           "tracked", "validated")
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)
BRANCH = (ast.If, ast.IfExp, ast.While, ast.For, ast.AsyncFor, ast.ExceptHandler,
          ast.comprehension, ast.match_case)


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def git(repo, *args):
    env = dict(PATH=os.environ["PATH"], LC_ALL="C", GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1",
               GIT_NO_REPLACE_OBJECTS="1", GIT_ALLOW_PROTOCOL="")
    return subprocess.check_output([
        "git", "--no-pager", "-C", str(repo.resolve()), "-c", "core.fsmonitor=false",
        "-c", "core.hooksPath=" + os.devnull, *args], env=env, timeout=30)


def tree(repo, rev):
    contents = {}
    for entry in git(repo, "ls-tree", "-r", "-z", "--full-tree", rev,
                     "--", "speedups", "tests").split(b"\0"):
        if entry.endswith(b".py"):
            info, name = entry.split(b"\t", 1)
            mode, kind, digest = info.split()
            if mode in (b"100644", b"100755") and kind == b"blob":
                contents[name.decode("ascii")] = digest.decode("ascii")
    return contents


def exports(root):
    aliases = None
    imports = {}
    for stmt in root.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.level == 1:
            for item in stmt.names:
                imports[item.asname or item.name] = (stmt.module, item.name)
        if (isinstance(stmt, ast.Assign) and any(isinstance(t, ast.Name)
                and t.id == "__all__" for t in stmt.targets)):
            require(isinstance(stmt.value, (ast.Tuple, ast.List)), "static __all__")
            aliases = stmt.value.elts
    require(aliases is not None, "__all__ absent")
    public = set()
    for node in aliases:
        require(isinstance(node, ast.Constant) and type(node.value) is str,
                "unsupported export")
        public.add(imports[node.value])
    return public


def shape(kind, fn):
    if fn is None:
        return (kind,)
    a = fn.args
    return (kind, type(fn).__name__, len(a.posonlyargs), tuple(x.arg for x in a.args),
            len(a.defaults), bool(a.vararg), bool(a.kwarg),
            tuple((x.arg, d is not None) for x, d in zip(a.kwonlyargs, a.kw_defaults)))


def declarations(tree):
    for node in tree.body:
        if not isinstance(node, (*DEFS, ast.ClassDef)) or node.name.startswith("_"):
            continue
        if isinstance(node, ast.ClassDef):
            methods = [m for m in node.body if isinstance(m, DEFS)]
            init = next((m for m in reversed(methods) if m.name == "__init__"), None)
            yield "", node.name, "class", node, init
            for method in methods:
                if not method.name.startswith("_"):
                    yield node.name, method.name, "method", method, method
        else:
            yield "", node.name, "function", node, node


def facts(name, source, suites, public, ids, shapes):
    rows, spellings = {}, {}
    if source is not None:
        for owner, label, kind, node, fn in declarations(source):
            s = ids.setdefault((owner, label), len(ids) + 1)
            sig = shapes.setdefault(shape(kind, fn), len(shapes) + 1)
            root = (name, owner or label) in public
            flags = ((w.METHOD if owner else 0) | (w.ROOT if root else 0) |
                     (w.DOC if ast.get_docstring(node, clean=False) is not None else 0))
            lines = fn.end_lineno - fn.lineno + 1 if fn else 0
            branches = sum(isinstance(n, BRANCH) for n in ast.walk(fn)) if fn else 0
            rows[s] = w.REC.pack(s, sig, flags, lines, branches)
            spellings[s] = label
    evidence = bytearray()
    tests = checks = 0
    for suite in suites:
        for group in [suite] + [n for n in suite.body if isinstance(n, ast.ClassDef)]:
            for fn in group.body:
                if not isinstance(fn, DEFS) or not fn.name.startswith("test_"):
                    continue
                tokens = set()
                for part in ast.walk(fn):
                    if isinstance(part, (ast.Name, ast.Attribute)) and isinstance(part.ctx, ast.Load):
                        tokens.add(part.id if isinstance(part, ast.Name) else part.attr)
                    checks += (isinstance(part, ast.Assert) or
                               isinstance(part, ast.Call) and
                               isinstance(part.func, ast.Attribute) and
                               part.func.attr.startswith("assert"))
                for s in sorted(spellings):
                    if spellings[s] in tokens:
                        evidence += w.HIT.pack(s, tests)
                tests += 1
    api = b"".join(rows[s] for s in sorted(rows)).hex() if source is not None else None
    return api, evidence.hex(), tests, checks


def rebuild(repo):
    refs = git(repo, "rev-list", "--first-parent", "--max-count=16", TIP, "--",
               "speedups/*.py", "tests/*.py").decode("ascii").splitlines()
    require(len(refs) == 16, "need full public package history")
    require(tree(repo, refs[0]) == tree(repo, TIP), "tip projection changed")
    refs[0] = TIP
    inventories = [({}, {}) for _ in MODULES]
    blobs, revisions = {}, []
    previous = None
    for rev in reversed(refs):
        objects = tree(repo, rev)
        require(previous != objects, "repeated generation")
        previous = objects
        # Only the named project package and its own tests are eligible.
        names = {"speedups/__init__.py", "tests/test_numpy_ranges.py"}
        names.update(f"speedups/{name}.py" for name in MODULES)
        names.update("tests/test_" + ("bytepairs" if m == "bytepair" else m) +
                     ".py" for m in MODULES)
        require(objects.keys() <= names, "unexpected module or suite")
        for blob in sorted(set(objects.values()) - blobs.keys()):
            blobs[blob] = ast.parse(git(repo, "cat-file", "blob", blob))
        trees = {p: blobs[oid] for p, oid in objects.items()}
        public = exports(trees["speedups/__init__.py"])
        modules = []
        for i, name in enumerate(MODULES):
            suffix = "bytepairs" if name == "bytepair" else name
            paths = ["tests/test_" + suffix + ".py"]
            if name == "ranges":
                paths.append("tests/test_numpy_ranges.py")
            suites = [trees[p] for p in paths if p in trees]
            api, hits, n, asserts = facts(name, trees.get(f"speedups/{name}.py"),
                                         suites, public, *inventories[i])
            prior = revisions[-1]["modules"][i][0] if revisions else api
            modules.append([api, prior, hits, n, asserts])
        revisions.append({"commit": rev, "modules": modules})
    text = json.dumps({"format": 1, "revisions": revisions}, separators=(",", ":"))
    return (text + "\n").encode("ascii")


def exact(left, right):
    return (type(left) is tuple and type(right) is tuple and len(left) == len(right)
            and all(type(a) is type(b) and a == b for a, b in zip(left, right)))


def scalar(v):
    return (v is None or (type(v) is int and -10**18 <= v <= 10**18)
            or (type(v) in (bytes, str) and len(v) <= 2048))


def replay(sample, reference):
    initial, count, fn, frames = sample
    require(type(initial) is tuple and 60 <= len(initial) <= 800, "inputs")
    require(150 <= count <= 2000 and all(map(scalar, initial)), "bounds")
    require(60 <= len(frames) <= 160 and len(frames) == len(reference), "frames")
    state = list(initial)
    control, incremental = (factory(initial, count, fn) for factory in (w.direct, w.edited))
    total = reached = peak = 0
    saved = []
    all_ids = tuple(range(count))
    for t, (updates, requests) in enumerate(frames):
        require(type(updates) is dict and type(requests) is tuple and len(requests) <= 200,
                "request layout")
        for i, v in updates.items():
            require(type(i) is int and 0 <= i < len(initial) and scalar(v), "edit")
            state[i] = v
        memo = {}
        depth = {}

        def visit(q):
            require(type(q) is int and 0 <= q < count, "question ID")
            if q in memo:
                return memo[q]
            depth[q] = 1

            def read(i):
                require(type(i) is int and 0 <= i < len(initial), "slot")
                return state[i]

            def ask(p):
                require(p < q, "back edge")
                answer = visit(p)
                depth[q] = max(depth[q], 1 + depth[p])
                return answer

            answer = fn(q, read, ask)
            require(scalar(answer), "scalar")
            memo[q] = answer
            return answer

        ordered = tuple(map(visit, requests))
        total += len(requests)
        reached += len(memo)
        require(exact(ordered, reference[t]), ("ordered", t))
        # Check every potential helper and detail too, including dormant modules.
        full = tuple(map(visit, all_ids))
        peak = max(peak, max(depth.values()))
        require(exact(full, control.apply(updates, all_ids)), ("direct", t))
        require(exact(full, incremental.apply(updates, all_ids)), ("edited", t))
        saved.append((ordered, incremental.apply({}, requests)))
    require(peak <= 24 and 2000 <= total <= 20000, "depth or requests")
    require(all(exact(*pair) for pair in saved), "old replies changed")
    return total, reached, peak


def witness():
    # One modified symbol, one new method and one removed method. Only
    # symbol 1 occurs in tests. Cover removal even on a growth-only history.
    r = w.REC.pack
    current = r(1, 10, w.ROOT | w.DOC, 10, 2) + r(2, 5, w.METHOD | w.ROOT, 3, 1)
    before = r(1, 9, w.ROOT | w.DOC, 10, 2) + r(3, 5, w.METHOD, 2, 0)
    hits = w.HIT.pack(1, 0) + w.HIT.pack(1, 1)
    x = [current, before, hits, 2, 3] + [None, None, b"", 0, 0] * (w.N - 1) + [w.ALL, 1]
    requests = tuple(range(w.COUNT - w.D, w.COUNT - w.D + w.K + 1))
    readers = [f(tuple(x), w.COUNT, w.compute) for f in (w.direct, w.edited)]

    def step(edits, result):
        for i, value in edits.items():
            x[i] = value

        def ask(q):
            return w.compute(q, x.__getitem__, ask)

        for reader in readers:
            require(reader.apply(dict(edits), ()) == (), "skipped page")
            require(exact(reader.apply({}, requests), result), "hand calculation")
        require(exact(tuple(map(ask, requests)), result), "opaque witness")

    untested = (2, 1, 1, 1, 1, 1, 1, 2, 3, 2, 13, 3, 1, 0)
    step({}, untested)
    step({w.VIEW: w.TOP}, (1, 0, 1, 0, 0, 0, 0, 2, 3, 2, 10, 2, 1, None))
    step({w.VIEW: w.METHODS}, (1, 1, 0, 1, 1, 1, 1, 2, 3, 0, 3, 1, 1, 0))
    step({w.HITS: hits + w.HIT.pack(2, 1), w.VIEW: w.ALL},
         (2, 1, 1, 1, 1, 0, 0, 2, 3, 2, 13, 3, 1, None))
    step({w.NEED: 2}, untested)
    step({w.API: None}, (0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 1, None))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", type=Path, metavar="LOCAL_CHECKOUT",
                        help="also require byte-for-byte reconstruction from local Git")
    args = parser.parse_args()
    raw = w.FIXTURE.read_bytes()
    if args.rebuild:
        require(rebuild(args.rebuild) == raw, "fixture changed")
    require(sha256(raw).hexdigest() == FIXTURE_SHA, "fixture digest")
    witness()
    parsed = json.loads(raw)
    require(parsed["format"] == 1 and len(parsed["revisions"]) == 16, "fixture format")
    require(parsed["revisions"][-1]["commit"] == TIP, "wrong tip")
    print("fixture", sha256(raw).hexdigest())
    for seed in (1, 2):
        for title, sample in w.cases(seed).items():
            data = replay(sample, w.expected(sample))
            print(title, seed, "requests, reached, depth", *data)


if __name__ == "__main__":
    main()
