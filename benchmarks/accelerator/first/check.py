"""Check with synthetic candidates, jobs and counter values. No real timing calls."""
from copy import deepcopy
from itertools import count
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
import execution as e
import tables
from protocol import need


SOLVER = """
def run(score, post, k, payload):
    state = dict(payload[0])
    result = []
    for edits, ids in payload[1]:
        state.update(edits)
        values = tuple(post(score(i, state.__getitem__) if state else score(i)) for i in ids)
        if k:
            values = tuple(sorted(range(len(ids)), key=values.__getitem__, reverse=True)[:k])
        result.append(values)
    return tuple(result)
"""
APP = SOLVER + """
def k():
    return 2
def score(item, read):
    return item - read("A")
def post(value):
    return value // 2
def special(payload):
    return run(score, post, 2, payload)
"""


def rejects(call):
    try:
        call()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("malformed evidence accepted")


def compiled(folder, name, source):
    path = folder / name
    path.write_text(source, encoding="ascii")
    return e.compile_source(path, p.pin(path))


def calls(folder):
    valid = compiled(folder, "valid.py", SOLVER)
    app = compiled(folder, "app.py", APP)
    wrong = compiled(folder, "wrong.py", "def run(*args): return False")
    raised = compiled(folder, "raise.py", "def run(*args): raise KeyError")
    need(e.probe(valid) == "ok" and e.probe(wrong) == "wrong" and e.probe(raised) == "exception"
         and e.probe(None) == "import", "probe admission")
    with e.fresh_module(valid, "one") as one, e.fresh_module(valid, "two") as two:
        need(one is not two and one.run.__code__ is not two.run.__code__, "code reuse")
    file = p.HERE.parent / "controls.py"
    controls = e.compile_source(file, p.pin(file))
    payload = (("A", 1),), (((), (4, 9, 4)), ((("A", 0),), (1, 3, 2)))
    args = (dict(app="C", k=2), payload, ((1, 0), (1, 2)), app, controls,
            {"A": valid, "B": raised, "C": wrong})
    for name in (*p.CONTROLS, "A"):
        need(e.invoke(name, *args, count(1, 13).__next__) == 13 and
             e.invoke(name, *args, None) == 1, "invocation or replay")
    for name, reason in (("B", "exception"), ("C", "wrong")):
        need(e.invoke(name, *args, count().__next__) == reason, "bad reply accepted")
    rejects(lambda: e.invoke("A", *args, count(0, 0).__next__))


def fake_panel(lock, choice):
    labels = p.descriptors()
    jobs = []
    for i, r in enumerate(p.requests(choice)):
        label, k = labels[r["app"]]
        n = max(k, 128)
        frames = 1 if r["scope"] == "first" else 8
        jobs.append(dict(r, label=label, k=k, frames=frames, positions=n*frames, input=p.mark(i),
                         answer=p.mark(i+1), repeat=None))
    result = dict(p.header(lock, choice), jobs=jobs)
    p.validate_panel(result, lock, choice)
    return result


def recorded(lock, choice, panel, build):
    states = {code: p.skipped(lock, code) or "ok" for code in p.slots(choice)}
    results = []
    for job in panel["jobs"]:
        order = p.order(job, states, build)
        family = p.FAMILY[job["app"]]
        times = {**dict(zip(p.CONTROLS, (110, 100, 130, 85))), "A": 50, "B": 60, "C": 60,
                 "D": 500, "E": 500, "F": 500, "G": 1 if build == "3.13" else 290, "H": 80}
        times["DEF"[p.FAMILIES.index(family)]] = 40
        results.append(dict(job=job, order=order, ns=[times[c] for c in order]))
    runtime = dict(python=build + ".8", os="Darwin", machine="arm64", hash_seed=p.SEED)
    data = dict(p.header(lock, choice), panel=p.mark(panel), runtime=runtime,
                probes=states, results=results)
    need(p.validate(data, lock, choice, panel) == build, "fake recording")
    return data


def decisions(folder):
    for code in p.CODES[:9]:
        home = folder / code
        home.mkdir()
        (home / "candidate.py").write_text(SOLVER, encoding="ascii")
    lock = p.manifest(folder, {"I": "example exclusion"})
    (folder / "I" / "candidate.py").write_text("raise SystemExit\n", encoding="ascii")
    other = p.manifest(folder, lock["rejected"])
    need(p.mark(lock) != p.mark(other), "source drift")
    _, tested, _ = e.prepare(other, None, folder)
    need(tested["I"] == "excluded" and tested["J"] == "missing", "review exclusions")
    panel = fake_panel(lock, None)
    pair = [recorded(lock, None, panel, tag) for tag in p.BUILDS]
    need(len(panel["jobs"]) == 96 and not set(p.DEV).intersection(p.CONFIRM), "split")
    for a, b in zip(*(d["results"] for d in pair)):
        need(a["order"] == b["order"][::-1], "reversal")
    selected = p.choose(pair, lock, panel)
    need(selected["picks"] == list("ABCDEF") and selected["overall"][-1] == "G", "selection")
    need(len(set(selected["seeds"])) == 12 and
         all(10**9 <= seed < 2*10**9 for seed in selected["seeds"]), "seed bounds")
    rejects(lambda: p.choose(pair[::-1], lock, panel))
    rejects(lambda: p.validate(pair[0], other, None, panel))
    for value in (True, 0, -1, 1.0, "bad"):
        bad = deepcopy(pair[0])
        bad["results"][1]["ns"][0] = value
        rejects(lambda: p.validate(bad, lock, None, panel))
    bad = deepcopy(pair[0])
    bad["results"][1]["order"].reverse()
    rejects(lambda: p.validate(bad, lock, None, panel))
    bad = deepcopy(panel)
    bad["jobs"][1]["input"] = bad["jobs"][0]["input"]
    rejects(lambda: p.validate_panel(bad, lock, None))
    bad = deepcopy(pair)
    for r, name in zip(bad, ("Direct", "A")):
        row = r["results"][3]
        row["ns"][row["order"].index(name)] = "wrong"
    rows, eligible, problems = p.pair(bad, lock, None, panel)
    need(len(rows) == 95 and "A" not in eligible and ("3.13", "Direct", "3", "wrong") in problems,
         "failure on a dropped pair")
    need("Development order" in "\n".join(tables.render(pair, lock, None, panel)), "screen report")
    panel = fake_panel(lock, selected)
    need(len(panel["jobs"]) == 900, "confirmation split")
    records = [recorded(lock, selected, panel, tag) for tag in p.BUILDS]
    report = "\n".join(tables.render(records, lock, selected, panel))
    need("Primary comparison of A" in report and "225/0/0" in report, "confirmation report")
    row = records[0]["results"][0]
    row["ns"][row["order"].index("A")] = "exception"
    report = "\n".join(tables.render(records, lock, selected, panel))
    need("No substitute" in report, "substitution after first-pick failure")


def main():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        calls(folder)
        data = dict(test=1)
        path = folder / "example.json"
        p.save(path, data)
        need(p.read(path) == data, "record")
        rejects(lambda: p.save(path, data))
        path.write_bytes(path.read_bytes().replace(b'"test":1', b'"test":2'))
        rejects(lambda: p.read(path))
        decisions(folder)
    print("Checked fresh calls, synthetic records, failures, exact selection and reporting.")


if __name__ == "__main__":
    main()
