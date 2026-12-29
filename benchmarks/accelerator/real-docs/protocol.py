"""Offline source and evidence checks for the registered heading index."""
import re

from corpus import ROOT, REVISION, PIN, digest, wire, inventory, need
from links import CASES, canonical, classify, case_stats
import json

FORMAT = "real-docs-1"
AUDIT = "de2611a6f776f6ce8c7342c4b9beeaef9a30bd088c7b25a45eec48ac0977ce74"
FILES = ("PLAN.md", "corpus.json", "corpus.py", "links.py", "workload.py", "protocol.py",
         "driver.py", "worker.py", "tables.py", "check.py")
BUILDS = ("3.13", "3.15")
METHODS = ("Direct", "Dictionary", "Cache", "Portable", "Bundled", "Indexed")
SEED = 813269
LIMIT = 2_000_000
WHEELS = {
    "3.13": ("583670f2abe81266d80e2cac27c6e6b6200644f070210766d1d34ad28d6da0d1",
             "f451483ea7bc74fb4f5ad96e367805a5ef9d8f208ec658af41e4dda0bbc11a6a"),
    "3.15": ("3454f99cbe2f9bbd77c5fb3dc876cf68c00a76c84d9e3303a98ae0b3dd1003b5",
             "2a1553d82e85b9728c6573f0d0466d7111e7070d45f055001295fe2b903d2b3a"),
}
FAILED = ("raised", "shape", "origin", "worker", "timeout", "wrong")


def package(build):
    tag = build.replace(".", "")
    wheel, binary = WHEELS[build]
    return dict(name=f"speedups_lab-0.21.0-cp{tag}-cp{tag}-macosx_11_0_arm64.whl",
                sha256=wheel, files={
                    "__init__.py": "484f66adafb7e35dec2cb479e04f5c93219398f1d4655672eed9063626bdf858",
                    "first.py": "6f1ce7575aad3180545de6f8c1e96edf2928810672ac3687a7a46c7e95e50037",
                    f"_fused.cpython-{tag}-darwin.so": binary,
                })


def key(obj):
    return digest(wire(obj))


def save(path, data):
    checksum = key(data)
    raw = wire(dict(record=data, sha256=checksum)) + b"\n"
    need(len(raw) < LIMIT, "oversized record")
    with path.open("xb") as f:
        f.write(raw)
    print(path.name, checksum, len(raw), "bytes")


def read(path):
    with path.open("rb") as f:
        raw = f.read(LIMIT)
    need(len(raw) < LIMIT, "oversized record")
    payload = json.loads(raw)
    need(set(payload) == {"record", "sha256"} and raw == wire(payload)+b"\n" and
         key(payload["record"]) == payload["sha256"], "record encoding or checksum mismatch")
    return payload["record"]


def audit_check(data, inventory_files):
    spans, targets = data["spans"], data["targets"]
    previous, ordinal, end = "", 0, 0
    known = set()
    for name, index, begin, stop, literal, path in spans:
        need(name in inventory_files and type(index) is type(begin) is type(stop) is int and
             index > 0 and begin >= 0 and stop-begin >= len(literal)+4, "bad source span")
        need(name > previous or name == previous and index > ordinal and begin >= end, "span order")
        need(classify(literal) in ("file", "self", "directory") and
             canonical(name, literal) == path, "link resolution")
        if path in inventory_files:
            known.add(path)
        previous, ordinal, end = name, index, stop
    need(known == set(targets), "target inventory")
    for case in CASES:
        row = data["cases"][case]
        expected = dict(case_stats(spans, targets, case), answer=row["answer"])
        need(wire(row) == wire(expected) and row["distinct_inputs"] == row["rows"], "task summary")
    need(key(data) == AUDIT, "changed Markdown audit")


def registration(audit):
    audit_check(audit, inventory()["files"])
    return dict(format=FORMAT, revision=REVISION, corpus=PIN, audit=audit, seed=SEED,
                files={name: digest((ROOT / name).read_bytes()) for name in FILES},
                wheels={build: package(build) for build in BUILDS})


def registered():
    fixed = read(ROOT / "registration.json")
    need(wire(fixed) == wire(registration(fixed["audit"])), "changed registration or study sources")
    return fixed


def methods(portable):
    return tuple(m for m in METHODS if not portable or m != "Bundled")


def rounds(portable):
    return 10 if portable else 6


def schedule(build, portable):
    names = methods(portable)
    n = len(names)
    pattern = (0, 1, 4, 2, 3) if portable else (0, 1, 5, 2, 4, 3)
    for i in range(rounds(portable)):
        for case in CASES if i % 2 == 0 else CASES[::-1]:
            offset = i + CASES.index(case) + SEED
            order = [names[(j+offset) % n] for j in pattern]
            if (build == BUILDS[1]) != (portable and i >= n):
                order.reverse()
            for method in order:
                yield dict(case=case, round=i, method=method)


def version(runtime):
    build = ".".join(runtime["python"].split(".")[:2])
    need(build in BUILDS and re.fullmatch(r"3\.1[35]\.[0-9]+", runtime["python"]) and
         runtime == dict(python=runtime["python"], os="Darwin", machine="arm64",
                         implementation="CPython", hash_seed=str(SEED)), "runtime mismatch")
    return build


def record(lock, runtime, portable, rows):
    build = version(runtime)
    return dict(format=FORMAT, registration=key(lock), runtime=runtime, wheel=package(build),
                portable_only=portable, rows=rows)


def validate(data, lock):
    runtime, portable, rows = data["runtime"], data["portable_only"], data["rows"]
    build = version(runtime)
    need(type(portable) is bool and type(rows) is list and
         wire(data) == wire(record(lock, runtime, portable, rows)), "record origin")
    for row, step in zip(rows, schedule(build, portable), strict=True):
        case = lock["audit"]["cases"][step["case"]]
        ns, status, answer = row["ns"], row["status"], row["answer"]
        expected = dict(step, input=case["input"], status=status, ns=ns, answer=answer)
        need(wire(row) == wire(expected), "wrong observation order or input")
        need(status in ("ok", *FAILED), "unknown status")
        if status in ("worker", "timeout"):
            need(ns is None, "failure without a clock")
        else:
            need(type(ns) is int and 0 < ns < 2**63, "invalid elapsed time")
        if status == "ok":
            need(answer == case["answer"], "wrong answer fingerprint")
        elif status == "wrong":
            need(type(answer) is str and re.fullmatch("[0-9a-f]{64}", answer)
                 and answer != case["answer"], "invalid mismatch")
        else:
            need(answer is None, "invalid failure fingerprint")
    return build


def paired(records, lock):
    need(tuple(validate(r, lock) for r in records) == BUILDS and
         records[0]["portable_only"] == records[1]["portable_only"], "different methods or builds")
    return records[0]["portable_only"]
