"""Independent alias, missing-path and hostile input checks. No real clock samples."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from copy import deepcopy
from itertools import count, product
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
import tables
from fixtures import links, require


def reference(root, base, text):
    target = (base / text).resolve()
    return target.is_relative_to(root) and target.exists()


def outcome(fn, base, text):
    try:
        answer = fn(base, text)
    except (OSError, RuntimeError, ValueError) as exc:
        return type(exc)
    require(type(answer) is bool, "non-boolean answer")
    return answer


def differential(root, methods):
    other = root.parent / "repo-longer"
    real = root / "real"
    sub = real / "sub"
    other.mkdir()
    sub.mkdir(parents=True)
    for path in (real / "paper.md", sub / "letter", root / "here", root / "News.MD",
                 root / "café", root / "a b", other / "outside"):
        path.touch()
    (root / "alias").symlink_to("real/sub")
    (root / "jump").symlink_to("../repo-longer")
    (root / "back").symlink_to(real)
    (root / "dangling").symlink_to("real/missing")
    (root / "loop").symlink_to("loop")
    (other / "inside").symlink_to("../repo/real")
    tests = [(root, name) for name in (
        "", ".", "./", "./here/", "missing/../here", "real/lost/../paper.md",
        "here/../here", "here/child", "alias/letter", "alias/../paper.md",
        "jump/outside", "jump/inside/paper.md", "jump/../repo/here",
        "dangling", "dangling/../paper.md", "back//sub/./letter", "loop", "loop/../here",
        "news.md", "NEWS.MD", "cafe\u0301", "cafÉ", "a b", "../repo-longer/outside")]
    for base in (root, real, root / "alias", root / "alias/..", root / "missing",
                 root / "jump", other, other / "inside", root / "here"):
        for a, b in product(("alias", "jump", "real", "here", "sub", "missing", "."),
                            ("..", "here", "letter", "sub", "outside", "paper.md", "inside")):
            tests.append((base, a + "/" + b))
        tests.extend((base, q) for q in ("", ".", "../here", "paper.md", "sub/letter"))
    expected = [outcome(lambda b, r: reference(root, b, r), b, r) for b, r in tests]
    for name, make in methods.items():
        check = make(root)
        for i in [*range(len(tests)), *reversed(range(len(tests)))]:
            b, r = tests[i]
            require(outcome(check, b, r) is expected[i],
                    f"{name} at probe {i} from {b.relative_to(root.parent)} with {r!r}")
    return 2 * len(tests)


def markdown(root, methods):
    docs = root / "docs"
    hidden = docs / ".drafts"
    hidden.mkdir(parents=True)
    (hidden / "note.md").write_text("[hidden](secret)")
    (docs / "index.md").write_text(
        "[ok](../a%20b#part) [fragment](#part) [other](scheme:x) [skip](two words) "
        "![image](img.png) [!](skip.md) [coded](x%3Ay) [again](../a%20b)\n", encoding="utf-8")
    found = [(label, decoded) for _, label, _, decoded in links(root)]
    require(found == [("../a%20b", "../a b"), ("img.png", "img.png"), ("x%3Ay", "x:y"),
                      ("../a%20b", "../a b")], "link extraction")
    inventory = tuple((base, decoded) for _, _, base, decoded in links(root))
    expected = (True, False, False, True)
    for stage in t.STAGES:
        for make in methods.values():
            t.evaluate(make, root, stage, inventory, expected)
        for wrong in ((False, True, True, False), (1, 0, 0, 1)):
            try:
                t.evaluate(lambda root: lambda b, text, it=iter(wrong): next(it),
                           root, stage, inventory, expected)
            except ValueError:
                continue
            raise AssertionError("accepted wrong order or type")


def smoke(methods):
    for case, stage in product(t.CASES, t.STAGES):
        _, *rows = t.schedule(case, stage)
        require(all(Counter(col) == Counter(t.NAMES * 2) for col in zip(*rows)), "positions")
        pairs = Counter(pair for row in rows for pair in zip(row, row[1:]))
        require(len(pairs) == 12 and set(pairs.values()) == {2}, "neighbor counts")
    env = dict(python=[3, 13, 0], arch="mock", os="test", hashseed=t.SEED)
    with (patch.multiple(t, CASES=("sparse",), sources=lambda: {}, methods=lambda: methods,
                         runtime=lambda: env, tick=count(1, 11).__next__),
          tempfile.TemporaryDirectory() as d):
        data = t.run(None, True)
        path = Path(d) / "clocks.json"
        path.write_bytes(t.encoded(data))
        require(t.read(path) == data, "synthetic record")
        rendered = StringIO()
        with redirect_stdout(rendered):
            tables.render([data])
        require("sparse |" in rendered.getvalue(), "report rendering")
        for i in range(5):
            changed = deepcopy(data)
            case = changed["cases"]["sparse"]
            row = case["stages"]["inventory"]
            if i == 0:
                row["warm"].reverse()
            elif i == 1:
                row["rounds"].pop()
            elif i == 2:
                row["rounds"][0][0][1] = True
            elif i == 3:
                case["metadata"]["links"] += 1
            else:
                changed["sources"]["added"] = "bogus"
            try:
                t.verify(changed)
            except ValueError:
                continue
            raise AssertionError("accepted altered record")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", action="store_true", help="also test packaged PathIndex")
    args = parser.parse_args()
    controls = dict(Normal=t.normal, Memo=t.memo, Prefix=t.prefix)
    methods = t.methods() if args.index else controls
    with tempfile.TemporaryDirectory() as d:
        root = Path(d).resolve() / "repo"
        root.mkdir()
        calls = differential(root, methods)
        markdown(root, methods)
    smoke(dict(methods, Index=methods.get("Index", t.normal)))
    print("OK", calls, "ordered probes per method,", ", ".join(methods), "and mock clocks")


if __name__ == "__main__":
    main()
