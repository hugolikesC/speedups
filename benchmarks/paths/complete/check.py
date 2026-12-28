"""Synthetic links, complete package passes and fake-clock record checks only."""
from collections import Counter
from copy import deepcopy
from itertools import count, product
from pathlib import Path
import re
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tables
from tables import t
from trial import f, require
from speedups.guarded import compile_guarded


def rejects(fn, *args):
    try:
        fn(*args)
    except (TypeError, ValueError, KeyError):
        return
    raise AssertionError("accepted invalid evidence")


def orders():
    for case in t.CASES:
        warm, *rounds = t.schedule(case)
        require(set(warm) == set(t.METHODS) and len(warm) == len(rounds) == 8, "warmup")
        require(all(set(row) == set(warm) for row in rounds), "permutations")
        require(all(len(set(col)) == 8 for col in zip(*rounds)), "positions")
        edges = Counter(pair for row in rounds for pair in zip(row, row[1:]))
        for a, b in product(warm, repeat=2):
            if a != b:
                require(edges[a, b] == 1 and sum(row.index(a) < row.index(b) for row in rounds) == 4,
                        "adjacency or precedence")


def expressions():
    original = t.original()
    candidate = t.variants()["Normal/Guarded"][1]()
    require(original.groups == candidate.groups == 1, "capture count")
    for left, target, end in product(("", "!", "!!", "[", "π!", "](q)"),
                                     ("", "foo", "a b", "b#two words", "#s", "a#b(c",
                                      "%2E%2E/item", "a\tb", "é", "a/b", "#x\ny", "a("),
                                     ("", ")", ")z", "\n", ")[](later)")):
        s = left + "](" + target + end
        def matches(rx):
            return [(m.span(), m.span(1), m.group(1)) for m in rx.finditer(s)]
        require(matches(original) == matches(candidate), "regex mismatch")
    require(candidate.findall("](truncated") == [] and
            candidate.findall("!](blocked)](kept)") == ["kept"], "closing delimiter and guard")


def hand_tree(root):
    docs = root / "docs"
    docs.mkdir()
    hidden = docs / ".hidden"
    hidden.mkdir()
    (hidden / "bad.md").write_text("[hidden](absent)", encoding="utf-8")
    (docs / "Ω.txt").write_text("notes", encoding="utf-8")
    (docs / "plot.png").touch()
    (docs / "b.md").touch()
    (docs / "a.md").write_text(
        "[name](%CE%A9.txt#Sec 1) [repeat](%CE%A9.txt) [blocked!](skip)\n"
        "[empty]() [here](#local) [external](https://example.invalid)\n"
        "![image](plot.png) [missing](dne) [encoded](a%3Ab) [broken](unfinished",
        encoding="utf-8")
    (root / "index.md").write_text("[folder](docs/) [page](docs/a.md)", encoding="utf-8")
    pages = (docs / "a.md", docs / "b.md", root / "index.md")
    links = tuple(f.links(root))
    status = tuple(t.controls.normal(root)(base, decoded) for _, _, base, decoded in links)
    require(tuple(x[1] for x in links) == ("%CE%A9.txt", "%CE%A9.txt", "plot.png", "dne",
                                          "a%3Ab", "docs/", "docs/a.md"), "raw labels")
    require(links[0][3] == "Ω.txt" and links[4][3] == "a:b", "percent decoding")
    require(status == (True, True, True, False, False, True, True), "expected matches")
    expected = pages, tuple((*row, ok) for row, ok in zip(links, status))
    for parts in t.variants().values():
        t.compare(t.pages(str(root), *parts), expected)
    answers = expected[1]
    rejects(t.compare, (pages[::-1], answers), expected)
    rejects(t.compare, (pages, (answers[2], *answers[1:])), expected)
    rejects(t.compare, (pages, ((*answers[0][:4], 1), *answers[1:])), expected)


def fake_record(home):
    # Test the pinned sparse fixture. No historical tree or repository access.
    calls = []
    def guarded(*args):
        calls.append(args)
        return compile_guarded(*args)

    env = dict(python="3.13.0", os="test", arch="mock", hashseed=t.SEED)
    root = home / "pins"
    root.mkdir()
    (root / "sample").write_bytes(b"tiny")
    with patch.object(t, "CASES", ("sparse",)), patch.object(t, "HERE", root), \
            patch.object(t, "ROOT", root), patch.object(t, "SOURCES", ("sample",)):
        (root / "sources.json").write_bytes(t.encode(t.manifest()))
        frozen = t.lock()
        with patch.object(re, "purge", wraps=re.purge) as purge:
            cases = t.run(home, t.variants(guarded), count(0, 19).__next__)
        require(purge.call_count == 72 and len(calls) == 36 and
                set(calls) == {("](", "!", t.SUFFIX)}, "one fresh regex per pass")
        body = dict(format=t.FORMAT, lock=frozen, runtime=env, cases=cases)
        t.verify(body, frozen)
        t.replay(body, t.run(home, t.variants()))
        require(set(tables.medians(cases["sparse"]).values()) == {38}, "synthetic medians")
        other = deepcopy(body)
        other["runtime"]["python"] = "3.15.0"
        rows = other["cases"]["sparse"]["rounds"]
        for i, order in enumerate(rows):
            for item in order:
                if item[0] == "Index/Guarded":
                    item[1] = 9999 if i == 0 else (13 if i <= 4 else 16)
        require(tables.medians(other["cases"]["sparse"])["Index/Guarded"] == 29, "exclude warmup")
        files = [root / "one.json", root / "two.json"]
        for path, value in zip(files, (body, other)):
            path.write_bytes(t.encode(value))
        require(b"Index/Guarded" in tables.report(files), "complete report")
        rejects(tables.report, [files[0], files[0]])
        for fault in ("zero", "bool", "order", "price", "missing", "labels", "answers", "lock"):
            changed = deepcopy(body)
            case = changed["cases"]["sparse"]
            if fault == "lock":
                changed["lock"] = "bad"
            elif fault in ("answers", "labels"):
                case["metadata"][fault] = "a"*64
            elif fault == "missing":
                case["rounds"].pop()
            elif fault == "order":
                case["rounds"][0].reverse()
            else:
                case["rounds"][1][0][1] = {"zero": 0, "bool": True, "price": -3}[fault]
            rejects(t.verify, changed, frozen)
        bad_order = deepcopy(body)
        bad_order["cases"]["sparse"]["page_order"] = "b"*64
        rejects(t.replay, bad_order, cases)
        files[0].write_bytes(files[0].read_bytes().replace(b"19", b"21", 1))
        rejects(t.read, files[0])
        (root / "sample").write_bytes(b"drift")
        rejects(t.lock)


def main():
    orders()
    expressions()
    with patch.object(f, "git", side_effect=AssertionError("unexpected Git access")):
        with tempfile.TemporaryDirectory() as folder:
            hand_tree(Path(folder).resolve())
        with tempfile.TemporaryDirectory() as folder:
            fake_record(Path(folder).resolve())
    print("Eight package variants, malformed links, order, source and synthetic clock checks passed.")


if __name__ == "__main__":
    main()
