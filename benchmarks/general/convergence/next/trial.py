"""Freeze, develop, lock one finite-event kernel, and confirm it on untouched applications."""
import argparse
from collections import Counter
import gc
from math import prod
import os
from pathlib import Path
import platform
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native
import study as p
from study import need

HASH_SEED = "280173"
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def orders(key, names, transfer):
    """Shuffled Williams square. Transfer uses two differently labeled copies."""
    m = len(names)
    need(5 <= m <= len(DIGITS) and (not transfer or m == 6), "schedule width")

    def perm(tag, value):
        return p.digest(f"{key}/{tag}/{value}".encode("ascii"))

    first = [(i+1)//2 if i % 2 else -i//2 for i in range(m)]
    labels = sorted(range(m), key=lambda i: perm("method", i))
    rows = []
    for offset in range(m):
        row = [(v+offset) % m for v in first]
        rows.append("".join(DIGITS[labels[i]] for i in row))
        if transfer:
            rows.append("".join(DIGITS[labels[1-i if i < 2 else i]] for i in row))
    return [DIGITS[:m], *sorted(rows, key=lambda row: perm("order", row))]


def jobs(checked, transfer):
    for code in p.APPS if transfer else p.ALL:
        slot = checked["slots"][code]
        if slot["status"] == "eligible":
            for seed in p.TEST if transfer else p.DEVELOP:
                yield code, seed, f"{code}/{seed}", slot["jobs"][str(seed)]


def fresh(table, histories):
    """Only immutable inputs. Preserve any alias between byte objects in this call."""
    saved = {}

    def copy(x):
        key = id(x)
        if key not in saved:
            saved[key] = memoryview(x).tobytes()
        return saved[key]
    return tuple(map(copy, table)), tuple((state, copy(data)) for state, data in histories)


def invoke(c, function, special, label, original, streams, tick):
    table, histories = fresh(original, streams)
    if special:
        def call(token):
            return function(label, table, histories)
    else:
        def call(token):
            return function(token)
    if tick is not None:
        gc.collect(0)
        start = tick()
    ticket = c.validate(table, histories)
    result = call(ticket)
    del ticket
    elapsed = tick() - start if tick is not None else None
    need((table, histories) == (original, streams), "changed input")
    return elapsed, result


def execute(c, lock, checked, choice, base, tick=None):
    """Repeat the entire schedule, including every checked call, even in clock-free replay."""
    transfer = choice is not None
    names = p.TRANSFER if transfer else p.methods(lock)
    winner = choice["chosen"] if transfer else None
    rows = {}
    last_code = None
    for code, seed, key, job in jobs(checked, transfer):
        if code != last_code:
            pin = lock["applications"][code]["sha256"] if transfer else lock["development"][code]
            app = p.module(base, code, pin)
            last_code = code
        label, table, histories = p.sample(c, app, seed)
        need(label == checked["slots"][code]["label"] and job["input"] == p.identity(table, histories),
             f"changed input after preflight {key}")
        expected = tuple(job["result"])
        methods = [app.special if m == "Special" else p.native_function(c, m, winner) for m in names]
        order = orders(key, names, transfer)
        ns, saved = {m: [] for m in names}, []
        if tick is not None:
            gc.collect()
        for step, sequence in enumerate(order):
            for digit in sequence:
                index = DIGITS.index(digit)
                method = names[index]
                elapsed, reply = invoke(c, methods[index], method == "Special", label, table,
                                        histories, tick)
                try:
                    p.exact(reply, expected)
                except ValueError as exc:
                    if method == "Special":
                        raise ValueError(f"changed specialist answer {key} {step}") from exc
                    raise p.Defect(dict(frozen=p.mark(lock), method=winner if method == "Locked" else method,
                                        key=key, step=step, input=job["input"], expected=expected,
                                        got=reply, failure="late answer")) from exc
                saved.append(reply)
                if tick is not None:
                    need(type(elapsed) is int and 0 < elapsed < 2**63, "timer resolution")
                    ns[method].append(elapsed)
        for reply in saved:
            p.exact(reply, expected)
        rows[key] = dict(order=order, ns=ns, info=job)
        del saved, reply
    return rows


def runtime(build):
    need(sys.implementation.name == "cpython" and gc.isenabled() and
         not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == HASH_SEED and
         getattr(sys, "_is_gil_enabled", lambda: True)(),
         "regular GIL CPython with GC and PYTHONHASHSEED=280173, without -I or -E")
    return dict(python=platform.python_version(), os=platform.system(), machine=platform.machine(),
                hash_seed=HASH_SEED, compiler=build)


def version(env, transfer):
    need(set(env) == {"python", "os", "machine", "hash_seed", "compiler"}
         and env["hash_seed"] == HASH_SEED and env["os"] == "Darwin" and env["machine"] == "arm64"
         and re.fullmatch(r"3\.(13|15)\.[0-9]+", env["python"]), "expected arm64 Darwin CPython")
    tag = env["python"].rsplit(".", 1)[0]
    need(transfer or tag == "3.13", "development build")
    info = env["compiler"]
    need(set(info) == {"version", "banner_sha256", "flags"}
         and info["flags"] == list(native.FLAGS) and re.fullmatch("[a-f0-9]{64}", info["banner_sha256"])
         and type(info["version"]) is str and 1 <= len(info["version"]) <= 180
         and info["version"].isprintable() and "/" not in info["version"], "compiler evidence")
    return tag


def header(lock, checked, choice):
    p.eligible(checked, lock, choice)
    return dict(format=p.FORMAT, frozen=p.mark(lock), eligibility=p.mark(checked),
                choice=p.mark(choice) if choice else None, phase="transfer" if choice else "development",
                methods=list(p.TRANSFER if choice else p.methods(lock)),
                sequence=[key for _, _, key, _ in jobs(checked, bool(choice))])


def validate(data, lock, checked, choice):
    """Check recorded raw evidence. Native and workload checks are separate."""
    expected = header(lock, checked, choice)
    need(set(data) == {"study", "runtime", "jobs"} and p.wire(data["study"]) == p.wire(expected),
         "study source or method drift")
    tag = version(data["runtime"], bool(choice))
    need(type(data["jobs"]) is dict and set(data["jobs"]) == set(expected["sequence"]), "job coverage")
    names = expected["methods"]
    for _, _, key, job in jobs(checked, bool(choice)):
        row = data["jobs"][key]
        order = orders(key, names, bool(choice))
        need(set(row) == {"order", "info", "ns"} and row["order"] == order
             and p.wire(row["info"]) == p.wire(job) and set(row["ns"]) == set(names),
             "schedule, input or outcome " + key)
        for method in names:
            values = row["ns"][method]
            need(type(values) is list and len(values) == len(order)
                 and all(type(v) is int and 0 < v < 2**63 for v in values),
                 "clock shape " + key + "/" + method)
    return tag


def twice(values):
    sample = sorted(values[1:])
    return sample[(len(sample)-1)//2] + sample[len(sample)//2]


def medians(data):
    return {key: {m: twice(data["jobs"][key]["ns"][m]) for m in data["study"]["methods"]}
            for key in data["study"]["sequence"]}


def select(lock, checked, data):
    """Rank submissions only. Ties keep the assignment order. Never use a transfer measurement."""
    validate(data, lock, checked, None)
    totals = medians(data)
    names = p.methods(lock)[len(p.BASE):]
    scores = {m: prod(row[m] for row in totals.values()) for m in names}
    ranked = sorted(names, key=scores.get)
    return dict(format=p.FORMAT, frozen=p.mark(lock), eligibility=p.mark(checked),
                development=p.mark(data), ranked=ranked, chosen=ranked[0],
                products={code: str(scores[code]) for code in names})


def development(lock, required=True):
    checked = p.read(p.HERE/"development-check.json")
    data = p.read(p.HERE/"development.json")
    choice = select(lock, checked, data)
    if required:
        need(p.wire(choice) == p.wire(p.read(p.HERE/"selection.json")), "changed selection")
    return checked, data, choice


def load_transfer(lock, choice):
    tested = p.read(p.HERE/"eligibility.json")
    p.eligible(tested, lock, choice)
    return tested


def preflight(c, lock, choice, base):
    registration = p.preflight(c, lock, choice, base)
    p.eligible(registration, lock, choice)
    print(Counter(r["status"] for r in registration["slots"].values()))
    for code, row in registration["slots"].items():
        if row["status"] != "eligible":
            print(code, row["status"], row["reason"])
    return registration


def unchanged(lock, choice, base):
    need(p.wire(lock) == p.wire(p.frozen(base if choice else None)), "source drift during run")
    if choice:
        need(p.wire(development(lock)[2]) == p.wire(choice), "selection changed during run")


def measure(c, compiler, lock, choice, base, out):
    from time import perf_counter_ns
    need(not out.exists() and not out.is_symlink() and out.parent.is_dir(), "choose a new record")
    env = runtime(compiler)
    version(env, bool(choice))
    checked = load_transfer(lock, choice) if choice else p.read(p.HERE/"development-check.json")
    signature = header(lock, checked, choice)
    need(p.wire(checked) == p.wire(preflight(c, lock, choice, base)), "changed eligibility")
    data = dict(study=signature, runtime=env,
                jobs=execute(c, lock, checked, choice, base, perf_counter_ns))
    validate(data, lock, checked, choice)
    unchanged(lock, choice, base)
    p.save(out, data)


def verify(c, lock, paths, base, replay):
    visited = set()
    for path in paths:
        data = p.read(path)
        stage = data["study"]["phase"]
        need(stage in ("development", "transfer"), "unknown phase")
        chosen, work = None, p.HERE.parent
        if stage == "transfer":
            chosen = development(lock)[2]
            work = base
            unchanged(lock, chosen, work)
            checked = load_transfer(lock, chosen)
        else:
            checked = p.read(p.HERE/"development-check.json")
            if (p.HERE/"selection.json").exists():
                need(p.mark(data) == development(lock)[2]["development"], "different development evidence")
        validate(data, lock, checked, chosen)
        if stage not in visited:
            need(p.wire(preflight(c, lock, chosen, work)) == p.wire(checked), "preflight disagreement")
            if replay:
                execute(c, lock, checked, chosen, work)
            visited.add(stage)
        unchanged(lock, chosen, work)
        print("Replayed" if replay else "Verified", path.name, p.mark(data))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    for flag in ("freeze", "check-dev", "develop", "lock", "check", "measure"):
        mode.add_argument("--" + flag, action="store_true")
    for flag in ("verify", "replay"):
        mode.add_argument("--" + flag, nargs="+", type=Path)
    parser.add_argument("--held-directory", type=Path, default=p.HERE/"applications")
    parser.add_argument("--reject", action="append", default=[], metavar="CODE=reason")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not __debug__ or args.measure != bool(args.out) or (args.reject and not args.freeze):
        parser.error("enable checks, pair --measure with --out and reserve --reject for freeze")
    if args.freeze:
        lock = p.freeze(args.held_directory, p.reasons(args.reject))
        p.save(p.HERE/"sources.json", lock)
        for group in ("kernels", "applications"):
            print(group, Counter(slot["status"] for slot in lock[group].values()))
        return
    lock = p.frozen()
    if args.lock:
        chosen = development(lock, required=False)[2]
        p.checked(p.HERE/"selection.json", chosen)
        print("Selected", chosen["chosen"], p.mark(chosen))
        return
    choice, base = None, p.HERE.parent
    if args.check or args.measure:
        choice, base = development(lock)[2], args.held_directory
        unchanged(lock, choice, base)
    with native.compiled(p.HERE, lock) as (c, compiler):
        if args.check_dev or args.check:
            entry = preflight(c, lock, choice, base)
            unchanged(lock, choice, base)
            p.checked(p.HERE/("eligibility.json" if choice else "development-check.json"), entry)
        elif args.measure or args.develop:
            measure(c, compiler, lock, choice, base, args.out or p.HERE/"development.json")
        else:
            verify(c, lock, args.verify or args.replay, args.held_directory, bool(args.replay))


if __name__ == "__main__":
    try:
        main()
    except p.Defect as exc:
        p.checked(p.HERE/("defect-" + p.mark(exc.details)[:16] + ".json"), exc.details)
        raise
