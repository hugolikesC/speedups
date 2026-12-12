"""Verify path maps and exact work counts. Real Git history is optional."""

import argparse
from pathlib import Path
from random import Random

from git_history import History, parse_changes, parse_tree
from incremental import PLANS, evaluate, lines, structure
from samples import CASES, generated, index


def require(ok):
    if not ok:
        raise AssertionError("History check failed")


def identity(data):
    return data


def compare(factory, expected, check):
    bodies = [v for tree in expected.values() for v in tree.values()]
    unique = set(bodies)
    reference = {r: {p: check(v) for p, v in tree.items()} for r, tree in expected.items()}
    for plan in PLANS:
        result = evaluate(factory(), check, plan)
        require(result.snapshots == reference)
        require(len({id(t) for t in result.snapshots.values()}) == len(reference))
        wanted = bodies if plan == "full" else unique
        require(result.stats["paths"] == len(bodies))
        require(result.stats["checks"] == len(wanted))
        require(result.stats["payload_bytes"] == sum(map(len, wanted)))


def fixtures():
    a, b, c = b"x = 1\n", b"x = 2\n", b"def broken(:\n"
    yield [{}, {b"a": a, b"b": b}, {b"moved": a, b"b": b, b"copy": a},
           {b"moved": c}, {}, {b"a": a, b"b": b}, {b"a": a, b"b": b}]
    for case in CASES:
        yield list(generated(case, 12, 7))
    rng = Random(52439)
    for _ in range(32):
        paths = [f"f{i}.py".encode() for i in range(9)]
        yield [{p: rng.choice((a, b, c, b"", b"pass\n")) for p in paths if rng.randrange(3)}
               for _ in range(rng.randrange(1, 10))]


def test_formats():
    # NUL framing preserves tabs, embedded newlines and non-UTF-8 names.
    old, new, empty = b"a" * 40, b"b" * 40, b"0" * 40
    strange = b"tab\tname\n\xff.py"
    initial = [b"100644 blob " + old + b"\ta.py", b"100755 blob " + old + b"\t" + strange,
               b"100644 blob " + old + b"\tignore.txt", b"120000 blob " + new + b"\tlink.py",
               b"160000 commit " + old + b"\tmodule.py"]
    tree = parse_tree(b"\0".join(initial) + b"\0")
    require(tree == {b"a.py": old, strange: old})
    targets = [b"1" * 40, b"2" * 40, b"3" * 40]
    parts = [targets[0], b":100644 000000 " + old + b" " + empty + b" D", b"a.py",
             b":000000 100644 " + empty + b" " + old + b" A", b"moved.py",
             b":100755 120000 " + old + b" " + new + b" T", strange,
             b":120000 100644 " + new + b" " + old + b" T", b"link.py",
             targets[1], targets[2],
             b":100644 100755 " + old + b" " + new + b" M", b"moved.py"]
    raw = b"\0".join(parts) + b"\0"
    require(parse_changes(raw, targets) ==
            [{b"a.py": None, b"moved.py": old, strange: None, b"link.py": old},
             {}, {b"moved.py": new}])
    for malformed in (raw[:-1], raw.replace(targets[1] + b"\0", b""),
                      raw.replace(b" D\0", b" R\0")):
        try:
            parse_changes(malformed, targets)
        except ValueError:
            continue
        raise AssertionError("Malformed records were accepted")


def check_history(root):
    source = History(root)
    direct = evaluate(source, identity, "full")
    # Compare the actual bytes, including when two different files have the same outline.
    for plan in PLANS[1:]:
        other = evaluate(History(root), identity, plan)
        require(other.snapshots == direct.snapshots)
    print("Pinned snapshots agree byte for byte on", direct.stats["paths"], "path results")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path)
    args = parser.parse_args()
    test_formats()
    require(lines(b"") == (0, 0, 0) and lines(b"a\n\tb") == (4, 2, 1))
    require(structure(b"def broken(:\n")[0] == "syntax")
    require(structure(b"class C: pass\nraise RuntimeError()") == ("ok", 2, (("ClassDef", "C", 1),)))
    for count, frames in enumerate(fixtures(), 1):
        for op in (identity, lines, structure):
            compare(index(frames), dict(enumerate(frames)), op)
    print("Passed Git format checks and", count, "synthetic histories on all four plans")
    if args.history:
        check_history(args.history)
