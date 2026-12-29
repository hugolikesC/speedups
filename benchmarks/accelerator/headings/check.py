"""Synthetic smoke and integrity checks. Never open or execute a submitted entry."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import marshal
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver
import oracle
import protocol as p
import reference
import tables
import worker


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, FileExistsError):
        return
    raise AssertionError("accepted altered evidence")


def correctness(tmp):
    pages = oracle.probes()
    wanted = tuple(map(oracle.lines, pages))
    p.need(tuple(map(reference.headings, pages)) == wanted, "reference and literal oracle differ")
    p.need(oracle.lines("###\t # #\n  ####\n # x##\n# x ##\n#\r\n# z\r") ==
           ((3, "#"), (4, ""), (1, "x##"), (1, "x"), (1, "z\r")), "literal title grammar")
    p.need(oracle.lines("~~~~\n# x\n~~~\n# y\n~~~~\r\n# z\n~~~~~ \t\n# seen") ==
           ((1, "seen"),), "literal fence grammar")
    p.need(p.fingerprint(("\ud83d\udce7",)) != p.fingerprint(("📧",)), "surrogate loss")
    sample = {"a.md": "", "b.md": "# β\r\n# twice\n# twice\n", "c.md": ""}
    names = {k: p.digest(v.encode()) for k, v in sample.items()}
    texts, answers, stats = p.panel(names, sample)
    p.need(texts == tuple(sample.values()) and stats["headings"] == 3 and
           stats["empty"] == 2 and answers[1][0] == (1, "β\r"), "preserved page inputs")
    reject(p.panel, names, dict(sample, **{"b.md": "# drift"}))
    tick = iter([101, 109]).__next__
    src = b"def headings(text): return ((1, text),)"
    p.need(worker.once(src, ("a", "b"), tick) == ("ok", 8, (((1, "a"),), ((1, "b"),))),
           "synthetic trigger")
    for bad in (b"return []", b"return ((True, 'x'),)", b"raise StopIteration"):
        p.need(worker.once(b"def headings(text): " + bad, ("",), None)[0] == "shape", "shape")
    p.need(worker.once(b"raise RuntimeError", (), None) == ("raised", None, None), "module failure")
    reject(p.lint, b"import os\ndef headings(text): return ()")
    if sys.version_info >= (3, 11):
        path = tmp / "pages"
        path.write_bytes(marshal.dumps(pages))
        expected = [[list(h) for h in rows] for rows in wanted]
        sig = p.fingerprint(wanted)
        result = driver.invoke(p.scanner(p.REF), path, expected, sig, False)
        p.need(result == ("ok", None, sig), "untimed fresh child")
        wrong = driver.invoke(b"def headings(text): return ()", path, expected, sig, False)
        p.need(wrong[0] == "wrong" and wrong[1] is None, "wrong-answer detection")


def orders():
    for build in p.BUILDS:
        rows = [row for _, row in p.schedule("dev", build)]
        p.need(all(set(col) == set(p.ARMS) for col in zip(*rows)), "position balance")
        counts = Counter(pair for row in rows for pair in zip(row, row[1:]))
        p.need(len(counts) == 16*15 and set(counts.values()) == {1}, "carryover balance")
        starts = Counter(row[0] for _, row in p.schedule("confirm", build, "DA"))
        p.need(starts == {p.REF: 6, "DA": 6}, "confirmation balance")


def mock_stage(stage, build):
    rt = dict(python="3." + build[1:] + ".0", machine="arm64", os="Darwin", gil=True)

    def fake(raw, path, expected, signature, timed):
        arm = raw.splitlines()[0][2:].decode() if raw.startswith(b"# ") else p.REF
        p.need(timed == (stage != "probe"), "wrong timer mode")
        if stage == "probe":
            if build == "315" and arm == "DE":
                return "raised", None, None
            return "ok", None, signature
        if stage == "dev":
            if arm == "DF" and build == "313":
                return "timeout", None, None
            if arm == "DG" and build == "315":
                return "wrong", 90, p.key("changed")
            # DA looks best on one build. DB and DC tie on both.
            times = {p.REF: 1000, "DA": 499 if build == "313" else 800, "DB": 700, "DC": 700}
            return "ok", times.get(arm, 1100), signature
        ns = 1000 if arm == p.REF else 500 if build == "313" else 2000
        return "ok", ns, signature

    with patch.object(driver, "runtime", return_value=(build, rt)), \
            patch.object(driver, "prepare", return_value=((), [])), \
            patch.object(driver, "invoke", side_effect=fake):
        driver.exercise(None, stage)


def archive(tmp):
    root = tmp / "headings"
    root.mkdir()
    for name in p.FILES:
        copyfile(p.ROOT / name, root / name)
    for code in p.CODES:
        dest = root / "entries" / code
        dest.mkdir(parents=True)
        (dest / "candidate.py").write_bytes(
            f"# {code}\ndef headings(text): raise AssertionError('never execute')\n".encode())
        for name in ("README.md", "check.py"):
            (dest / name).write_bytes(b"# Synthetic fixture\n")
    with patch.object(p, "ROOT", root), redirect_stdout(StringIO()):
        # Synthetic metadata only, with the required inventory cardinality and aggregate size.
        sizes = iter([15402531-2982] + [1]*2982)
        cases = {s: {"rows": [[next(sizes), 0, p.key(())] for _ in ids]}
                 for s, ids in p.manifests().items()}
        lock = p.registration(cases)
        p.save("registration.json", lock)
        reject(p.save, "registration.json", lock)
        for stage in ("probe", "dev"):
            for build in p.BUILDS:
                mock_stage(stage, build)
        _, probes, dev, _, _ = p.archive("dev")
        pick = p.select(lock, probes, dev)
        p.need(pick["ranking"][:3] == ["DB", "DC", "DA"] and pick["winner"] == "DB",
               "selection or tie order")
        p.need(not {"DE", "DF", "DG"}.intersection(pick["ranking"]), "failed entries selected")
        p.save("selection.json", pick)
        for build in p.BUILDS:
            mock_stage("confirm", build)
        bundle = p.archive()
        p.need("did not meet" in tables.report("confirm", *bundle), "ignored a held-out loss")
        p.need("timeout" in tables.report("dev", *bundle), "hidden development failure")
        for field, value in (("round", 1), ("arm", "DO"), ("answer", p.key("bad")),
                             ("status", "stopped"), ("ns", True)):
            changed = deepcopy(dev[0])
            changed["rows"][0][field] = value
            reject(p.validate, changed, "dev", "313", lock, probes)
        forged = deepcopy(dev)
        forged[0]["rows"][0]["ns"] += 1
        reject(p.frozen, lock, probes, forged)
        forged[0]["rows"][0]["status"] = "worker"
        p.need(p.select(lock, probes, forged)["winner"] is None, "failed control selected")
        (root / "entries" / "DA" / "candidate.py").write_bytes(b"def headings(x): return ()\n")
        reject(p.locked)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--docs", type=Path, default=p.PRIOR)
    args = parser.parse_args()
    with patch.object(p, "PRIOR", args.docs.resolve()), TemporaryDirectory() as location:
        orders()
        correctness(Path(location))
        archive(Path(location).resolve())
    print("Checked synthetic inputs, process boundary, orders, selection, losses and archive drift.")
