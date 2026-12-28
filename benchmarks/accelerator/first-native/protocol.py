"""Enrollment, balanced first-call trials and strict offline checks."""
import gc
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANEL = HERE.parent
sys.path.insert(0, str(PANEL))
try:
    import oracle as o
    import study as s
    from oracle import need
finally:
    sys.path.pop(0)

FORMAT = "first-native-v1"
SUITE = "7706cc5058d85d16e3dcef924819ac95dd02efc431db57ef065591a4f960bd31"
SEEDS = (41257369, 91586033)
HASH_SEED = "691817"
SCOPES = ("frame", "whole")
ARMS = "DSOPN"
LABELS = dict(zip(ARMS, ("Direct", "Special", "Old", "Portable", "Native")))
FILES = ("PLAN.md", "driver.py", "protocol.py", "check.py", "tables.py")
PACKAGE = ("__init__.py", "_native_build.py", "_extensions.py", "fastprogram.py",
           "_integers.py", "accelerator.py", "fused.c")
REVISIONS = {
    "O": "cf4c1469c532f4f8c9d19a4b9643ad40b4b1e4a1",
    "N": "ac923cb370af26421de7d023cfd53dedbc154448",
}
BUNDLES = {
    "O": "90e90799aa28b5085dfdb7dd8d476828cfa6cd311b19862063e78a3fea160d65",
    "N": "7bf31cbf5a172955486ece6c326e16cca1eba93a1f6e6c20cc2caa6a37d1b257",
}


def schedule(tag):
    """One invocation per method per round. Each method visits each slot."""
    def key(label):
        return s.digest(f"{FORMAT}/{tag}/{label}".encode("ascii"))
    arms = sorted(ARMS, key=key)
    offsets = sorted(range(5), key=key)
    return ["".join(arms[(i+j) % 5] for j in (0, 1, 4, 2, 3)) for i in offsets]


def tags(codes=o.CODES):
    for code in codes:
        for seed in SEEDS:
            for kind in o.KINDS:
                for scope in SCOPES:
                    yield f"{code}.{seed}.{kind}.{scope}"


def suite():
    need(s.digest((PANEL / "sources.json").read_bytes()) == SUITE, "wrong application suite")
    return s.locked(PANEL)["apps"]


def application(code, digest):
    # load() compiles the locked bytes into a new module. The timing copy
    # never runs the generator, descriptor or oracle before the first call.
    return s.load(PANEL / code / "workload.py", code, digest)


def jobs(code, digest):
    family = o.FAMILY[code]
    owner = application(code, digest)
    label, k = o.descriptor(owner, family)
    prior = {}
    for seed in SEEDS:
        samples = o.generate(owner, family, seed, k)
        again = o.generate(owner, family, seed, k)
        need(samples == again and o.descriptor(owner, family) == (label, k),
             "unstable application or seed")
        for kind, payload in samples.items():
            expected, facts = o.answer(owner, family, payload, k)
            need(prior.get(kind) != facts["input"], "two seeds produced an identical job")
            prior[kind] = facts["input"]
            initial, frames = payload
            for scope in SCOPES:
                data = (initial, frames[:1]) if scope == "frame" else payload
                answer = expected[:1] if scope == "frame" else expected
                tag = f"{code}.{seed}.{kind}.{scope}"
                meta = dict(input=o.stamp(data), answer=o.stamp(answer), k=k,
                            frames=len(data[1]), positions=sum(len(x) for _, x in data[1]))
                yield tag, meta, data, answer


def inputs(apps):
    return {tag: meta for code in o.CODES
            for tag, meta, _, _ in jobs(code, apps[code])}


def manifest(packages, registered):
    need(set(packages) == set(REVISIONS), "missing package")
    for name, hashes in packages.items():
        need(set(hashes) == set(PACKAGE) and s.fingerprint(hashes) == BUNDLES[name],
             "unexpected package snapshot")
    need(set(registered) == set(tags()), "incomplete job lock")
    return dict(format=FORMAT, suite=SUITE, methods=LABELS, seeds=list(SEEDS),
                hashes={name: s.digest((HERE / name).read_bytes()) for name in FILES},
                revisions=REVISIONS, packages=packages, inputs=registered)


def locked(regenerate=True):
    value = s.read(HERE / "sources.json")
    apps = suite()
    registered = inputs(apps) if regenerate else value["inputs"]
    need(s.wire(value) == s.wire(manifest(value["packages"], registered)), "source lock mismatch")
    return value


def bind(code, digest, engines):
    family = o.FAMILY[code]
    direct, special, old, portable, native = (application(code, digest) for _ in ARMS)
    ranked = family == "RANK"

    def previous(payload):
        initial, frames = payload
        op = engines["O"].integers(old.score, old.post, dict(initial) if initial else None,
                                    old.k() if ranked else None)
        return tuple(op.apply(items, dict(changes)) for changes, items in frames)

    def first(engine, app):
        def apply(payload):
            return engine.first_integers(app.score, app.post, payload,
                                         k=app.k() if ranked else None)
        return apply

    return {"D": lambda payload: s.c.direct(direct, family, payload),
            "S": special.special, "O": previous, "P": first(engines["P"], portable),
            "N": first(engines["N"], native)}


def reason(stage, exc):
    kind = type(exc).__name__
    if not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,47}", kind):
        kind = "Exception"
    return f"{stage}.{kind}"


def observation(method, payload, expected, pin, clock):
    job = o.fresh(payload)
    gc.collect(0)
    before = clock() if clock else 0
    try:
        result = method(job)
    except Exception as exc:
        return None, reason("call", exc)
    elapsed = clock() - before if clock else None
    if clock:
        need(duration(elapsed), "invalid clock interval")
    try:
        need(o.stamp(job) == pin, "changed input")
    except Exception as exc:
        return None, reason("input", exc)
    try:
        o.compare(result, expected)
    except Exception as exc:
        return None, reason("answer", exc)
    return elapsed, None


def trial(tag, methods, payload, expected, meta, clock=None, repeat=False):
    orders = schedule(tag)
    if clock is None and not repeat:
        orders = orders[:1]
    errors, rows = {}, []
    for index, order in enumerate(orders):
        row = []
        for arm in order:
            ns, error = observation(methods[arm], payload, expected, meta["input"], clock)
            if error:
                errors[str(index)+arm] = error
            row.append(ns)
        rows.append(row)
    return dict(orders=orders, ns=rows, errors=errors)


def run(pin, engines, codes, clock=None, previous=()):
    apps = suite()
    result = {}
    for i, code in enumerate(codes):
        for tag, meta, data, expected in jobs(code, apps[code]):
            need(s.wire(pin["inputs"][tag]) == s.wire(meta), f"job changed {tag}")
            methods = bind(code, apps[code], engines)
            replay_all = any(record["jobs"][tag]["errors"] for record in previous)
            row = trial(tag, methods, data, expected, meta, clock, replay_all)
            for record in previous:
                need(record["jobs"][tag]["errors"] == row["errors"], f"failure changed {tag}")
            if row["errors"]:
                print(tag, row["errors"], file=sys.stderr)
            result[tag] = row
        if (i+1) % 11 == 0:
            print("Completed", code, file=sys.stderr, flush=True)
    return result


def duration(ns):
    return type(ns) is int and 0 < ns < 10**15


def validate_trial(tag, row):
    need(type(row) is dict and set(row) == {"orders", "ns", "errors"}, "trial shape")
    need(row["orders"] == schedule(tag), "schedule changed")
    errors = row["errors"]
    need(type(errors) is dict and all(
        re.fullmatch("[0-4][DSOPN]", key) and type(value) is str and
        re.fullmatch(r"(call|input|answer)\.[A-Za-z][A-Za-z0-9_]{0,47}", value)
        for key, value in errors.items()), "invalid failure record")
    need(type(row["ns"]) is list and len(row["ns"]) == 5, "missing round")
    for i, (order, values) in enumerate(zip(row["orders"], row["ns"])):
        need(type(values) is list and len(values) == 5, "missing call")
        for arm, value in zip(order, values):
            need(value is None if str(i)+arm in errors else duration(value),
                 "invalid or missing observation")


def version(host):
    need(type(host) is dict and set(host) == {"python", "os", "machine", "hash_seed"} and
         host["hash_seed"] == HASH_SEED and host["os"] in ("Linux", "Darwin") and
         re.fullmatch(r"[A-Za-z0-9_.-]{1,48}", host["machine"]) and
         re.fullmatch(r"3\.(13|15)\.[0-9]{1,3}", host["python"]), "unexpected runtime")
    return host["python"].rsplit(".", 1)[0]


def validate(record, pin):
    need(type(record) is dict and set(record) == {"lock", "runtime", "setup", "jobs"} and
         record["lock"] == s.fingerprint(pin), "wrong record or source lock")
    setup = record["setup"]
    need(set(setup) == {"N", "O", "P"} and duration(setup["P"]), "invalid setup")
    for method in "NO":
        data = setup[method]
        need(type(data) is dict and set(data) == {"build", "load", "size", "sha256"} and
             duration(data["build"]) and duration(data["load"]) and
             type(data["size"]) is int and 0 < data["size"] <= 10**8 and
             re.fullmatch("[0-9a-f]{64}", data["sha256"]), "invalid extension record")
    need(type(record["jobs"]) is dict and set(record["jobs"]) == set(tags()),
         "missing or extra case")
    for tag, row in record["jobs"].items():
        validate_trial(tag, row)
    return version(record["runtime"])


def pair(records, pin):
    need([validate(r, pin) for r in records] == ["3.13", "3.15"], "expected 3.13 then 3.15")
    need(all(records[0]["runtime"][k] == records[1]["runtime"][k] for k in ("machine", "os")),
         "different recorded host families")
