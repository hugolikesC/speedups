"""Synthetic positive and negative controls. No study files are opened."""
from copy import deepcopy
from hashlib import sha256
from itertools import combinations_with_replacement, product
import json
from math import isclose
from random import Random

import audit


def ensure(ok):
    if not ok:
        raise AssertionError("unexpected audit result")


def reject(action, text):
    try:
        action()
    except ValueError as error:
        ensure(text in str(error))
    else:
        raise AssertionError("accepted invalid " + text)


def counts(rows, order):
    result = [0, 0, 0]
    for mask in rows:
        for slot in order:
            j = int(slot) - 1
            result[j] += 1
            if not mask & (1 << j):
                break
    return result


def exhaustive():
    # Construct actual legal observations, independently of subset inequalities.
    tested = legal = 0
    for n in range(1, 4):
        for rows in combinations_with_replacement(range(8), n):
            valid = {(0, 0, 0)}
            for mask in rows:
                allowed = [s for s in range(1, 8) if s == 7 or s & ~mask]
                valid = {tuple(x + (s >> i & 1) for i, x in enumerate(v))
                         for v in valid for s in allowed}
            calls = {k: counts(rows, k) for k in audit.FIXED}
            calls["pilot"] = [n] * 3
            for v in product(range(n+1), repeat=3):
                calls["X"] = list(v)
                try:
                    audit.check_calls(n, rows.count(7), calls, list(calls))
                    ok = True
                except ValueError:
                    ok = False
                ensure(ok == (v in valid))
                tested += 1
                legal += ok
    return tested, legal


def dump(x):
    return json.dumps(x).encode()


def fixture():
    plan = dict(selection="Q", final="T", entry_points="XY", cycles=2, warmups=2,
                seeds=[17, 23], hash_seed="13", sources={"source.py": "a"*64},
                workloads={"Q": "b"*64, "T": "c"*64})
    pins = {**plan["sources"], "X/order.py": "d"*64, "Y/order.py": "e"*64}
    names = audit.FIXED + ["pilot", "X"]
    passed = {}
    for k in names:
        t = 100000 if k == "pilot" else 81730
        passed[k] = dict(positions=dict(batches=134, positions=53794),
                         aliases=dict(batches_per_view=311, positions_per_view=38166,
                                      accepted_per_view=14097, repeated_callable_batches=21,
                                      alias_calls=t, slot_calls=t))
    eligibility = dict(python="3.13.0", passed=passed, failed={"Y": "invalid"}, sources=pins)
    files = {"plan.json": dump(plan), "eligibility.json": dump(eligibility)}
    sources = {**pins, "eligibility.json": sha256(files["eligibility.json"]).hexdigest()}
    masks = list(range(8))*13
    calls = {k: counts(masks, k) for k in audit.FIXED}
    calls["pilot"] = [96 + x for x in counts(masks[96:], "123")]
    calls["X"] = counts(masks, "321")

    def run(split, group, seed):
        rng, cases = Random(seed), []
        for i, direct in enumerate([10, 10, 1000]):
            times = dict.fromkeys(names, direct)
            times.update({"X": [5, 5, 1500][i], "132": [9, 9, 1000][i], "213": [10, 10, 900][i]})
            if split != "selection":
                times["pilot"] = direct // 2
            rounds = []
            for _ in range(2):
                rng.shuffle(names.copy())
            for _ in range(2):
                base, offsets = names.copy(), list(range(len(names)))
                rng.shuffle(base)
                rng.shuffle(offsets)
                for j in offsets:
                    order = base[j:] + base[:j]
                    rounds.append(dict(order=order, ns={k: times[k] for k in order}))
            cases.append(dict(name=f"{group.lower()}-{i}", size=104, matches=13,
                              audit_calls=deepcopy(calls), rounds=rounds))
        raw = dict(split=split, python="3.13.0", os="synthetic", machine="synthetic",
                   methods=names, hash_seed="13", seed=seed, cases=cases, sources=sources.copy(),
                   choice=None if split == "selection" else "X", top="X" if split == "selection" else "pilot")
        if split != "source":
            raw["sources"][group + "/cases.py"] = plan["workloads"][group]
        return raw

    files["selection.json"] = dump(run("selection", "Q", 17))
    files["selected.json"] = dump(dict(choice="X", seed=17,
                                       scores={"X": (9/5 * 9/5 * 900/1500)**(1/3),
                                               "pilot": 0.9},
                                       selection_sha256=sha256(files["selection.json"]).hexdigest()))
    return files, run("final", "T", 17), run("source", "s", 23)


def main():
    files, final, source = fixture()
    run = lambda data: audit.verify(dump(data), files.__getitem__)
    ensure(audit.verify(files["selection.json"], files.__getitem__)["choice"] is None)
    for data in (final, source):
        report = run(data)
        ensure((report["focus"], report["top"], report["best_fixed"]) == ("X", "pilot", "132"))
        ensure(isclose(report["vs_123"]["geomean"], (8/3)**(1/3)))
        ensure(isclose(report["vs_123"]["sum_ratio"], 1020/1510))
    original = files["selected.json"]
    broken = json.loads(original)
    broken["scores"]["X"] *= 1.01
    files["selected.json"] = dump(broken)
    reject(lambda: run(final), "selection score mismatch")
    files["selected.json"] = original
    rows = final["cases"][0]["rounds"]
    bad = [
        (["top"], "X", "automatic score"),
        (["choice"], "pilot", "choice"),
        (["seed"], 17.0, "expected integer"),
        (["sources", "T/cases.py"], "0"*64, "pins"),
        (["cases", 0, "rounds", 0, "ns", "123"], True, "nanoseconds"),
        (["cases", 0, "rounds", 0, "order"], rows[1]["order"], "position balance"),
        (["cases", 0, "audit_calls", "123"], [104, 53, 26], "fixed prefixes"),
        (["cases", 0, "audit_calls", "X"], [13, 104, 104], "witnesses"),
        (["cases", 0, "audit_calls", "X"], [26, 26, 104], "witnesses"),
        (["cases", 0, "audit_calls", "pilot"], [104, 52, 26], "pilot prefix"),
    ]
    for path, new, reason in bad:
        changed = node = deepcopy(final)
        for step in path[:-1]:
            node = node[step]
        node[path[-1]] = new
        reject(lambda: run(changed), reason)
    impossible = deepcopy(final)
    for k in audit.FIXED:
        impossible["cases"][0]["audit_calls"][k][int(k[2])-1] = 52
    reject(lambda: run(impossible), "negative truth cell")
    # This proposed prefix would pass slots 1 and 2 on every sample.
    # Slot 3 always fails, so the pilot could never put it last.
    masks = [3]*100 + [1]*50 + [2]*20 + [0]*30
    witness = {k: counts(masks, k) for k in audit.FIXED}
    witness["pilot"] = witness["123"]
    reject(lambda: audit.check_calls(200, 0, witness, list(witness)), "pilot prefix")
    rows[0], rows[1] = rows[1], rows[0]
    reject(lambda: run(final), "seeded order")
    reject(lambda: audit.parse('{"k":1,"k":2}'), "duplicate")
    files["selection.json"] += b" "
    reject(lambda: run(source), "selection lock")
    files["selection.json"] = files["selection.json"][:-1]
    admission = json.loads(files["eligibility.json"])
    admission["passed"]["123"]["aliases"]["slot_calls"] += 1
    files["eligibility.json"] = dump(admission)
    reject(lambda: run(source), "screen call count")
    admission["passed"]["123"]["aliases"]["slot_calls"] -= 1
    del admission["passed"]["123"]
    files["eligibility.json"] = dump(admission)
    reject(lambda: run(source), "partition")
    # The half-nanosecond gap is below binary64 resolution at this scale.
    huge = 2**55
    pair = [[dict(ns={"123": huge, "X": huge + i, "pilot": huge}) for i in range(2)]]
    times = audit.scores(pair, ["123", "X", "pilot"])
    ensure(audit.best(times, ["X", "pilot"]) == "pilot")
    times["X"] = times["pilot"]
    ensure(audit.best(times, ["pilot", "X"]) == "X")
    tested, legal = exhaustive()
    print(f"OK. Three splits, {len(bad)+8} corruptions, {tested} witness triples ({legal} feasible).")


if __name__ == "__main__":
    main()
