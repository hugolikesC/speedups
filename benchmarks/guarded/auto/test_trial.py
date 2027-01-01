"""Synthetic enrollment and replay tests. No real workloads, Git access or clocks."""

from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from itertools import count
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
import legacy
import tables
import patterns

a, b, need = t.a, t.b, t.need


def rejects(fn):
    try:
        fn()
    except (ValueError, re.error, FileExistsError):
        return
    raise AssertionError("missing rejection")


def parser_cases():
    examples = [
        (r"\bORDER-(?P<ref>[0-9]{1,10})", 0, " ORDER-21 ", "Boundary"),
        (rb"(?<=:)(?=(?P<name>AB[0-9]!))AB\d", 0, b":AB3!", "Assertions"),
        (rb"^TOKEN-(?:\d{0,3})?", int(re.M), b"\nTOKEN-2", "Boundary"),
        (r"\A\w{1,6}", int(re.A), "open", "Control"),
        (r"(?P<code>[a-z]{3})\d", int(re.I), "XYZ7", "Control"),
        (r"[A-Z].{1,3}B", int(re.S), "A\nB", "Control"),
    ]
    for src, flags, text, role in examples:
        dot = b"." if type(text) is bytes else "."
        job = a.prepare((src, flags, (text+dot*1600, dot*16000)))
        need(job.meta["shape"] == role, "assignment")
        need(b.inspect_windows(job) == (role != "Control"), "promotion")
        for stage in b.STAGES:
            for name in b.METHODS:
                b.once(job, name, stage, None)
    samples = ("a"*2048, "b"*16384)
    for expression in (r"a+", r"(?=a(?=b))a", r"a(?<=b)", r"a|b", r"(a)\1",
                       r"(?i:a)", r"(a){2}", r"(?<=a{1,9})a", r"a{,4}", "a" * 385,
                       r"(?:a)?", r"(?=a|b)a", r"(?=a)"*5+"a", r"(?!"+"b"*97+")a"):
        rejects(lambda: a.prepare((expression, 0, samples)))
    for flags in (True, int(re.X), -2):
        rejects(lambda: a.prepare(("a", flags, samples)))
    rejects(lambda: a.prepare(("a", 0, ("a", "a"*17000))))
    with patch.object(a, "LIMIT", 50), patch.object(a, "oracle", side_effect=AssertionError):
        rejects(lambda: a.prepare(("a?"*25+"X", 0, samples)))
    # Greedy search succeeds immediately. An implicit end check would not.
    with patch.object(a, "LIMIT", 100000):
        rejects(lambda: a.prepare(("^H"+"a?"*18, 0, ("H"+"a"*1500, "."*16384))))


def arithmetic():
    rows = [[["Auto", 500], ["Direct", 1000]]]
    for i in range(8):
        items = [["Auto", i + 1], ["Direct", 2*(8 - i)]]
        rows.append(items if i % 2 else items[::-1])
    need(b.medians({"series": rows}, "series") == (18, 9), "exclude warmup and use both middles")
    need(tables.stats([(18, 9), (9, 9), (9, 18)]).startswith("3 | 1 / 1 / 1 | 1.000 "),
         "strict outcomes and geometric mean")


def fixtures():
    return {
        "A": (r"\bORDER-(?P<n>[0-9]{1,10})(?::[a-z]{1,3})?", 0, " ORDER-", ":ok", "xORDER-bad "),
        "B": (rb"(?<=:)(?=(?P<code>ID-[0-9]{1,10}!))ID-(\d{1,10})", 0, ":ID-", "!", ":ID-bad "),
        "C": (r"([a-z]{2}):([0-9]{1,10})", int(re.I | re.A), "AZ:", "", "ab:x "),
        "CU": (r"a*", 0, "a", "", "bad"),
    }


def install(target):
    for code, args in fixtures().items():
        path = t.path(target, code)
        path.parent.mkdir(parents=True)
        text = "PARAMS = " + repr(args) + "\n" + """
def label():
    return 'generated-test'

def cases(seed):
    src, flags, prefix, end, bad = PARAMS
    encode = str.encode if type(src) is bytes else str
    item = prefix + str(seed) + end
    def case(token):
        docs = (item + '.' * 1200, token * (16384 // len(token) + 1) + item)
        return src, flags, tuple(map(encode, docs))
    return {'ordinary': case('.'), 'adverse': case(bad)}
"""
        path.write_text(text, encoding="ascii")


def previous_double():
    # Stand in for the independent older loader. This function never opens
    # an earlier source, workload, manifest or result.
    def load(code, path, pin, seeds):
        bundle = {}
        for seed in seeds:
            for kind in a.KINDS:
                spec = ("aa", "!", "(?P<x>b?)")
                docs = ("!aaab" + str(seed), "."*16400)
                rx = patterns.reference(*spec)
                result = tuple(tuple(patterns.signature(m) for m in rx.finditer(s)) for s in docs)
                bundle[f"{seed}/{kind}"] = SimpleNamespace(spec=spec, docs=docs, expected=result,
                                                           info=dict(positions=2))
        return "legacy-test", bundle

    pins = {code: None for code in a.CODES}
    pins["A"] = sha256(b"synthetic").hexdigest()
    return SimpleNamespace(APPS=None, application_path=lambda *_: None,
                           check_paths=lambda *_: None, jobs=SimpleNamespace(load_app=load),
                           lockfile=lambda: dict(applications=pins), seeds=lambda _: [1111, 7777])


def commands(root):
    apps = root/"synthetic"
    install(apps)
    env = dict(python="3.13.0", machine="test", os="mock", hashseed=b.HASHSEED)
    with patch.object(t, "APPS", apps), patch.object(t, "LOCK", root/"sources.json"), \
         patch.object(legacy, "LOCK", root/"legacy.json"), \
         patch.object(legacy, "previous", return_value=previous_double()), \
         patch.object(b, "runtime", return_value=env), \
         patch.object(t, "perf_counter_ns", count(0, 17).__next__), \
         patch.object(legacy, "perf_counter_ns", count(0, 19).__next__), redirect_stdout(StringIO()):
        def cli(*args):
            t.main(list(map(str, args)))

        with patch.object(a, "load", side_effect=AssertionError):
            cli("--freeze", "--held-directory", apps)
        cli("--check", "B")
        lock = t.lockfile()
        need(len(set(t.seeds(lock))) == 2 and min(t.seeds(lock)) > 2, "seed derivation")
        left, right = root/"left.json", root/"right.json"
        cli("--measure", "--out", left)
        env["python"] = "3.15.0"
        cli("--measure", "--out", right)
        rejects(lambda: cli("--measure", "--out", right))
        cli("--verify", left, right)
        cli("--replay", left, right)
        record = b.read(left)
        need(record["rows"]["CU"]["reason"] == "quantifier", "rejected exercise")
        need(record["rows"]["D"] == {"missing": True}, "missing exercise")
        report = tables.render([left, right], lock)
        need("3 of 99" in report and "1.0000×" in report, "paired count and sensitivity")
        mismatch = deepcopy(record)
        mismatch["rows"]["B"]["label"] = "different-label"
        b.save(root/"changed.json", mismatch)
        report = tables.render([root/"changed.json", right], lock)
        need("2 of 99" in report and "B differed" in report, "cross-release mismatch")
        rejects(lambda: tables.render([right, left], lock))
        for problem in ("pin", "seed", "duration", "extra", "order", "type", "same"):
            damaged = deepcopy(record)
            jobs = list(damaged["rows"]["A"]["jobs"].values())
            stage = jobs[0]["series"]
            if problem == "pin":
                damaged["manifest"] = "broken"
            elif problem == "seed":
                damaged["seeds"][0] = 1
            elif problem == "duration":
                stage[0][0][1] = True
            elif problem == "extra":
                stage.append(stage[0])
            elif problem == "order":
                stage[1].reverse()
            elif problem == "type":
                jobs[0]["meta"]["changed"] = 1
            else:
                jobs[0]["meta"]["first_input"] = jobs[2]["meta"]["first_input"]
            rejects(lambda: t.verify(damaged, lock))

        legacy.main(["--freeze"])
        legacy.main(["--check", "A"])
        for file, version in ((root/"first.json", "3.13.0"), (root/"second.json", "3.15.0")):
            env["python"] = version
            legacy.main(["--measure", "--out", str(file)])
            legacy.main(["--verify", str(file)])
            legacy.main(["--replay", str(file)])
        legacy.main(["--report", str(root/"first.json"), str(root/"second.json")])
        rejects(lambda: t.verify(b.read(root/"first.json"), lock))
        t.path(apps, "A").write_text("pass", encoding="ascii")
        rejects(t.lockfile)
        left.write_bytes(left.read_bytes().replace(b'"manifest"', b'"changed"'))
        rejects(lambda: b.read(left))


if __name__ == "__main__":
    need(len(a.CODES) == 99 and a.CODES[-1] == "CU", "spreadsheet order")
    for stage in b.STAGES:
        orders = b.orders("synthetic", stage)[1:]
        need(Counter(r[0] for r in orders) == Counter({"Direct": 4, "Auto": 4}), "balance")
    parser_cases()
    arithmetic()
    with TemporaryDirectory() as temp:
        commands(Path(temp))
    print("PASS synthetic applications, fake clocks, independent freezes, replay, reports and rejections")
