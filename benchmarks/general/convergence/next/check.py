"""Isolated synthetic tests. No submitted C files or actual applications are opened."""
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from itertools import count
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest.mock import patch
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native
import study as p
import tables
import trial as t
from study import need


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, TypeError, KeyError):
        return
    raise AssertionError("accepted invalid source, job or recording")


def balance():
    for m in range(5, 38):
        names = tuple(range(m))
        digits, *scored = t.orders("example", names, False)
        need(len(set(scored)) == m and len(digits) == m, "development rows")
        for row in scored:
            need(Counter(digits) == Counter(row), "round")
        for column in zip(*scored):
            need(Counter(digits) == Counter(column), "position")
    first, *rounds = t.orders("example", p.TRANSFER, True)
    need(len(set(rounds)) == 12, "transfer rows")
    for column in zip(*rounds):
        need(Counter(first*2) == Counter(column), "position twice")
    edges = Counter(pair for row in rounds for pair in zip(row, row[1:]))
    for a in first:
        for b in first:
            if a != b:
                need(edges[a, b] == 2 and sum(row.index(a) < row.index(b) for row in rounds) == 6,
                     "transfer neighbor and precedence balance")
    need(t.twice([999, 5, 2, 4]) == 8 and t.twice([999, 1, 8, 2, 4]) == 6, "warm and medians")
    need(p.CANDIDATES == (*p.ALL[19:26], *p.ALL[26:52]) and len(p.ALL) == 99 and
         p.CANDIDATES[0] == "T" and p.CANDIDATES[-1] == "AZ" and p.APPS[19] == "BA"
         and p.APPS[-1] == "CU", "assignment")
    reject(p.reasons, ["T=first", "T=duplicate"])
    reject(p.reasons, ["T="])
    reject(p.reasons, ["ZZ=unknown"])


def budget():
    methods = p.BASE + p.CANDIDATES
    item = dict(info=dict(states=256, alphabet=256, resets=256, constant=128,
                          events=262144, histories=128, input="a"*64, result=[255]*128),
                order=t.orders("job", methods, False),
                ns=dict.fromkeys(methods, [2**63-1]*(len(methods)+1)))
    body = {f"{code}/928637": item for code in p.ALL}
    need(len(p.wire(body)) + 20_000 < p.LIMIT, "full development record bound")


def gates():
    rows = {tag: {f"A/{seed}": dict.fromkeys(p.TRANSFER, 200) for seed in p.TEST}
            for tag in tables.BUILDS}
    for by_key in rows.values():
        for times in by_key.values():
            times["Locked"] = 100
    need(tables.classify(rows, "A")[:2] == (True, True), "exact GM gate")
    job = rows["3.15"][f"A/{p.TEST[0]}"]
    job["Special"] = 199
    need(tables.classify(rows, "A")[:2] == (False, True), "one-unit miss")
    job["Plain4"] = 100
    need(tables.classify(rows, "A")[:2] == (False, False), "control tie")


def scalar(table, q, events):
    for event in events:
        q = table[event][q]
    return q


def engines(c, lock):
    rng = Random(5519)

    def example(table, jobs):
        answers, constant = p.oracle(table, jobs)
        expected = tuple(scalar(table, s, events) for s, events in jobs)
        p.exact(answers, expected)
        if len(table[0]) <= 9:
            need(constant == sum(len({scalar(table, start, events) for start in range(len(table[0]))}) == 1
                                 for _, events in jobs), "constant maps")
        p.check_native(c, lock, None, "synthetic", table, jobs, answers)
        copy, streams = t.fresh(table, jobs)
        need((copy, streams) == (table, jobs), "copy")

    row = bytes((1, 0))
    table = row, row
    jobs = ((0, row), (1, row), (0, b""), (0, b""), (0, b"\1"*17))
    repeated, histories = t.fresh(table, jobs)
    need(repeated[0] is repeated[1] is histories[0][1] is histories[1][1], "aliased fresh bytes")
    example(table, jobs)
    example((b"\0",), ())
    example((bytes((0, 1, 0)),), ((1, bytes(80)),)*128)
    for s, a in ((1, 1), (2, 2), (7, 13), (255, 1), (1, 256), (256, 256)):
        table = tuple(bytes(rng.randrange(s) for _ in range(s)) for _ in range(a))
        group = tuple((rng.randrange(s), bytes(rng.randrange(a) for _ in range(n)))
                      for n in (0, 1, 2, 8, 31, 32, 33, 127, 512, 1024, 2049))
        for n in range(1, len(group)+1):
            example(table, group[:n])
    example((bytes(range(256)),)*256, ((255, bytes(range(256))*256),)*4)
    valid = ((0, b""),)
    for bad in ([], (), (b"",), (bytearray(1),), (b"\1",), (bytes(1),)*257):
        reject(c.validate, bad, valid)
    for bad in ([], ((True, b""),), ((1, b""),), ((0, b"\1"),), ((0, bytes(65537)),),
                ((0, bytes(65536)),)*5, valid*129):
        reject(c.validate, (b"\0",), bad)
    for method in p.methods(lock):
        reject(p.native_function(c, method, None), object())
    reject(p.exact, (False,), (0,))


APP = '''
def cases(seed):
    table = (bytes([1, 2, 3, 0]), bytes([1, 1, 3, 1]))
    events = bytes((seed >> i) & 1 for i in range(32)) * 128
    return {"Tiny | case": (table, tuple((i % 4, events) for i in range(8)))}

def special(label, table, histories):
    answers = []
    for state, stream in histories:
        for event in stream:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)
'''


def put(base, code, name, contents):
    (base/code).mkdir(parents=True, exist_ok=True)
    (base/code/name).write_bytes(contents)


def prepare(out):
    out.mkdir()
    for f in p.SOURCES:
        shutil.copyfile(p.HERE/f, out/f)
    for code in ("A", "B", "T", "AA", "AZ", "BA", "CU"):
        put(out.parent, code, "workload.py", APP.encode())
    for code in ("T", "AA"):
        put(out/"kernels", code, "kernel.c", (out/"control.c").read_bytes())
    put(out/"kernels", "AZ", "kernel.c", b'#error "precommitted rejection must not compile"\n')
    held = out/"applications"
    put(held, "A", "workload.py", APP.encode())
    put(held, "B", "workload.py", b"def cases(seed): return {}\n")
    put(held, "BA", "workload.py", (APP + "\ndef special(*args): return (True,)\n").encode())


def fake(c, compiler, lock, entry, choice, version):
    base = p.HERE/"applications" if choice else p.HERE.parent
    env = dict(python=version, os="Darwin", machine="arm64", hash_seed=t.HASH_SEED, compiler=compiler)
    # Each call consumes two consecutive integers. No actual durations are taken.
    jobs = t.execute(c, lock, entry, choice, base, count(1, 101).__next__)
    data = dict(study=t.header(lock, entry, choice), runtime=env, jobs=jobs)
    t.validate(data, lock, entry, choice)
    return data


def workflow(c, compiler, lock):
    held = p.HERE/"applications"
    dev = p.preflight(c, lock, None, p.HERE.parent)
    p.save(p.HERE/"development-check.json", dev)
    data = fake(c, compiler, lock, dev, None, "3.13.0")
    p.save(p.HERE/"development.json", data)
    choice = t.select(lock, dev, data)
    need(choice["chosen"] == "T", "assignment tie")
    modified = deepcopy(data)
    modified["jobs"]["A/928637"]["ns"]["AA"][1:] = [100]*6
    need(t.select(lock, dev, modified)["chosen"] == "AA", "lower product")
    for field in ("clock", "order", "answer", "lock"):
        altered = deepcopy(data)
        row = altered["jobs"]["A/928637"]
        if field == "clock":
            row["ns"]["T"][2] = True
        if field == "order":
            row["order"][1] = row["order"][2]
        if field == "answer":
            row["info"]["result"][0] += 1
        if field == "lock":
            altered["study"]["frozen"] = "0"*64
        reject(t.select, lock, dev, altered)
    reject(t.validate, data | {"runtime": data["runtime"] | {"python": "3.15.0"}}, lock, dev, None)
    p.save(p.HERE/"selection.json", choice)
    with patch.object(Path, "read_bytes", guarded_read):
        need(b"[T]" in tables.render(True), "development evidence")
    wrong = dict(choice, chosen="AA")
    original_read = p.read
    with patch.object(p, "read", side_effect=lambda file: wrong if file.name == "selection.json"
                      else original_read(file)):
        reject(t.development, lock)
    entry = p.preflight(c, lock, choice, held)
    p.save(p.HERE/"eligibility.json", entry)
    need([r["status"] for r in entry["slots"].values()] ==
         ["eligible", "changed input failure", "special failure", "missing"], "all statuses")
    files = [p.HERE/"development.json"]
    for version in ("3.13.0", "3.15.0"):
        data = fake(c, compiler, lock, entry, choice, version)
        path = p.HERE/("py" + version[:4].replace(".", "") + ".json")
        p.save(path, data)
        files.append(path)
    t.verify(c, lock, files, held, True)
    result = tables.render(False, held)
    need(b"changed input failure" in result and b"special failure" in result and
         b"&#124;" in result, "report completeness")
    holder = held/"A"/"workload.py"
    holder.write_bytes(APP.encode()+b"# drift\n")
    reject(p.frozen, held)
    p.frozen()  # No held files are needed for the decision.
    files[-1].write_bytes(files[-1].read_bytes()+b" ")
    reject(p.read, files[-1])


ordinary_read = Path.read_bytes


def guarded_read(self):
    if "applications" in self.parts:
        raise AssertionError("development touched held applications")
    return ordinary_read(self)


def synthetic(parent):
    out = parent/"next"
    prepare(out)
    with ExitStack() as stack:
        for attr, new in dict(HERE=out, ALL=("A", "B", "T", "AA", "AZ", "BA", "CU"),
                              APPS=("A", "B", "BA", "CU"),
                              CANDIDATES=("T", "AA", "AZ")).items():
            stack.enter_context(patch.object(p, attr, new))
        lock = p.freeze(out/"applications", {"AZ": "synthetic mismatch"})
        p.save(out/"sources.json", lock)
        with native.compiled(out, lock) as (c, compiler):
            engines(c, lock)
            workflow(c, compiler, lock)
            try:
                p.check_native(c, lock, None, "wrong", (b"\0",), ((0, b"\0"),), (1,))
            except p.Defect as exc:
                need(exc.details["got"] == (0,) and exc.details["expected"] == [1], "defect evidence")
            else:
                raise AssertionError("silent native disagreement")


if __name__ == "__main__":
    balance()
    gates()
    budget()
    with TemporaryDirectory() as work:
        synthetic(Path(work))
    print("Native and Python checks passed with synthetic events and deterministic counter values.")
