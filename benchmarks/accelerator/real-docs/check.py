"""Synthetic gate and artificial clock checks. Optional untimed release-wheel exercise."""
import argparse
from collections import Counter
from copy import deepcopy
from itertools import count
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver
from corpus import need, wire, digest
import links
import protocol as p
import tables
import worker
import workload

DOCS = {
    "README.md": (
        "# Hello ###\n[x](guide/a.md) [again](./guide/a.md#x) [self](#hello)\n"
        "[`guide`](guide/) [bad](missing/) [escape](../outside.md)\n"
        "[remote](https://example.invalid/other.md) [code](app.py)\n"
        "![picture](ignored.md) `[example](hidden.md)`\n"
        "~~~text\n# hidden\n[no](guide/a.md)\n~~~~\n"),
    "guide/README.md": "[a](a.md) [up](../README.md)\n",
    "guide/a.md": (
        "  ## A ##\n###\n# not#\n####### too deep\n   ````py\n# fenced\n"
        "```\n## still fenced\n````\n   #### B   \n## A\n"),
}


def rejects(call):
    try:
        call()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("bad evidence accepted")


def sample():
    audit, answers = links.analyze(DOCS)
    need(audit["counts"]["unresolved"] == 2 and audit["counts"]["matched"] == 10, "filter")
    need(audit["cases"]["All"]["rows"] == 6 and audit["cases"]["Unique"]["rows"] == 3, "cases")
    need(links.parse(DOCS["guide/a.md"])[0] ==
         ((2, "A"), (3, ""), (1, "not#"), (4, "B"), (2, "A")), "headings")
    for src, ordinal, start, end, literal, dest in audit["spans"]:
        need(DOCS[src][start:end].endswith("]("+literal+")"), "source span")
        if dest is not None:
            need(workload.target((src, ordinal, literal)) == dest, "normalization")
    return audit, answers


def implementations(audit, answers):
    def nested(prepare, finish, items):
        return tuple(map(finish, map(prepare, items)))

    fake = ModuleType("speedups.first")
    fake.map_stages = fake.map_stages_bundled = nested
    with patch.dict(sys.modules, {"speedups": ModuleType("speedups"), "speedups.first": fake}):
        for case in p.CASES:
            events, docs = links.payload(DOCS, audit, case)
            for method in p.METHODS:
                ns, status, reply = worker.once(method, events, docs, count(3, 11).__next__)
                need((ns, status, wire(reply)) == (11, "ok", answers[case]), "method outcome")
    need(not worker.shape((("doc", ((True, "title"),)),), 1), "bool level")
    need(not worker.shape([("doc", ())], 1), "list container")
    bad = worker.once("bad", (), {}, count(70, 4).__next__)
    need(bad == (4, "raised", None), "exception outcome")
    need(driver.worker_reply(b"6 ok\nother", b"reference", True)[1] == "wrong", "mismatch")
    need(driver.worker_reply(b"0 ok\nx", b"x", False) == (0, "ok", digest(b"x")), "replay")
    rejects(lambda: driver.worker_reply(b"0 ok\nx", b"x", True))


def schedules(audit, portable):
    lock = dict(audit=audit)
    data = []
    for tag in p.BUILDS:
        runtime = dict(python=tag+".1", implementation="CPython", machine="arm64",
                       os="Darwin", hash_seed=str(p.SEED))

        def observe(case, method):
            return (300 if method == "Portable" else 200), "ok", audit["cases"][case]["answer"]

        rec = driver.collect(lock, runtime, portable, observe, False)
        data.append(rec)
        p.validate(rec, lock)
        n, rounds = len(p.methods(portable)), p.rounds(portable)
        need(len(rec["rows"]) == n*rounds*2, "schedule length")
        for case in p.CASES:
            names = [r["method"] for r in rec["rows"] if r["case"] == case]
            orders = [names[i:i+n] for i in range(0, len(names), n)]
            for col in zip(*orders):
                need(len(set(col)) == n and set(Counter(col).values()) == {rounds//n}, "position")
            edges = Counter((x, y) for r in orders for x, y in zip(r, r[1:]))
            need(len(edges) == n*(n-1) and set(edges.values()) == {rounds//n}, "neighbors")
    p.paired(data, lock)
    rejects(lambda: p.paired(data[::-1], lock))
    report = "\n".join(tables.render(data, lock))
    need("0.66667" in report and "0/0/"+str(rounds) in report, "loss disclosure")
    for field, value in (("ns", 0), ("ns", True), ("round", False), ("input", "drift"),
                         ("method", "other"), ("answer", "wrong")):
        bad = deepcopy(data[0])
        bad["rows"][0][field] = value
        rejects(lambda: p.validate(bad, lock))
    failed = deepcopy(data)
    failed[0]["rows"][0].update(status="raised", answer=None)
    report = "\n".join(tables.render(failed, lock))
    need("incomplete" in report and "raised" in report, "failure retained")
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"synthetic.json"
        p.save(path, data[0])
        need(p.read(path) == data[0], "record round trip")
        rejects(lambda: p.save(path, data[0]))
        path.write_bytes(path.read_bytes().replace(b'"ok"', b'"no"'))
        rejects(lambda: p.read(path))


def release(wheel, audit, answers):
    build = p.version(driver.runtime())
    with TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        site = root / "site"
        driver.stage_wheel(wheel, site, build)
        for case in p.CASES:
            path = root / (case+".json")
            raw = wire(links.payload(DOCS, audit, case))
            path.write_bytes(raw)
            for method in p.METHODS:
                got = driver.observe(site, (path, digest(raw)), method, answers[case], False)
                need(got == (0, "ok", digest(answers[case])), "synthetic release worker " + method)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--wheel", type=Path, help="also replay synthetic tasks with the release wheel")
    args = cli.parse_args()
    audit, answers = sample()
    implementations(audit, answers)
    for portable in (False, True):
        schedules(audit, portable)
    if args.wheel:
        release(args.wheel, audit, answers)
    print("Verified synthetic headings, ordered events, controls, schedules, failures and tables.")


if __name__ == "__main__":
    main()
