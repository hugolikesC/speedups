"""Recompute the two sorting decisions directly from the published records.

Run with Python 3.10+ and the path of benchmarks/accelerator. No study module
is imported, no native code is loaded and no timing is performed. The four
final timing files anchor the hashes of their manifests and dependencies.
This checks the record, not the original runtime, clocks or unseen binaries.
"""

from fractions import Fraction
from hashlib import sha256
import json
from math import prod
from pathlib import Path
from random import Random
import sys


BASE = ["Pairs", "Passes", "Heap", "Buckets", "Runs"]
ENTRIES = ["D" + chr(65 + i) for i in range(15)]
NATIVE = ["Radix", "Chains"]
BUILDS = {"313": "3.13.18", "315": "3.15.3"}
SIZES = (4096, 64)
DEV = "development"
TEST = "confirmation"
STAGES = (DEV, TEST)
PORT = "ties"
COMP = "native-ties"
ROOTS = {
    (PORT, "313"): "ba99e744ebdee9f67a11bfe0dec89bb958a4da1fe5742a4847d2fc81d3fa435c",
    (PORT, "315"): "2ac79d057b2ca127190b42c966898878c77f35012445be1d682609b3dc786de8",
    (COMP, "313"): "a9756e7d50c54fbd505e0d17089226667f79f694c80138f72beb6d75f5ef1b05",
    (COMP, "315"): "7975b4b402f6015a0a9ed842bb1d846efadcd4147e1b060991d5397afbaa84b5",
}
DEV_FILES = ["development.json", "development313.json", "development315.json"]
CODE = ["PLAN.md", "compile_rank.py", "experiment.py", "runs/rankruns.c", "buckets/rankbuckets.c"]


def require(ok, what):
    if not ok:
        raise ValueError(what)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "repeated JSON key")
    return result


def digest(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def application(i):
    lead, last = divmod(i, 26)
    return (chr(64 + lead) if lead else "") + chr(65 + last)


def split(stage):
    for i in range(99):
        g, h = divmod(i, 11)
        if ((h - 4*g) % 11 in {0, 4, 8}) == (stage == DEV):
            yield i, application(i)


def schedule(study, stage, i, n, methods):
    native = study == COMP
    rng = Random(n + (83719 + 97*i if native else 99871 + 173*i))
    width = 1 if stage == DEV and not native else len(methods)
    blocks = (1 if native else 4) if stage == DEV else 2
    order = methods.copy()
    result = []
    for _ in range(blocks):
        rng.shuffle(order)
        for shift in range(width):
            result.append(order[shift:] + order[:shift])
    return result


def check_job(job, i, methods, context):
    n, limit, k = job["n"], job["limit"], job["returned"]
    require(job["seed"] == 604501 + i, context + " seed")
    require(limit is None or (type(limit) is int and limit >= 0), context + " limit")
    require(k == (n if limit is None else min(limit, n)), context + " prefix")
    for key in ("input_digest", "keys_digest", "positions_digest"):
        require(digest(job[key]), context + " " + key)
    groups, peak, tied = job["distinct"], job["largest"], job["tied"]
    require(1 <= groups <= n and 1 <= peak <= n and groups + peak - 1 <= n <= groups * peak,
            context + " group sizes")
    require(0 <= tied <= min(n, k + peak - 1) and tied != 1, context + " tie count")
    calls = job["calls"]
    require(set(calls) == set(methods), context + " callback names")
    for method, (p, s) in calls.items():
        require(p == n and type(s) is int and tied <= s <= n, context + " callback budget")
        if method in BASE:
            require(s == (n if method in BASE[:3] else tied), context + " control work")


def extract(record, manifest, context):
    """Return twice each median in integer nanoseconds to retain half units."""
    jobs = manifest["jobs"]
    require(len(record["data"]) == len(jobs), context + " job count")
    results = {}
    for job, (letter, size, raw) in zip(jobs, record["data"]):
        label = f"{context} {letter}/{size}"
        require((letter, size) == (job["letter"], job["n"]), label + " job order")
        samples = {m: [] for m in manifest["methods"]}
        require(len(job["rounds"]) == len(raw), label + " round count")
        for order, times in zip(job["rounds"], raw):
            require(len(times) == len(order), label + " method count")
            for name, value in zip(order, times):
                require(type(value) is int and value > 0, label + " invalid time")
                samples[name].append(value)
        medians = {}
        for method, times in samples.items():
            times.sort()
            mid = len(times) // 2
            medians[method] = times[mid - 1] + times[mid]
        results.setdefault(size, {})[letter] = medians
    return results


def compare(rows, selected, control):
    pairs = {name: (values[selected], values[control]) for name, values in rows.items()}
    wins = sum(a < b for a, b in pairs.values())
    losses = [name for name, (a, b) in pairs.items() if a > b]
    result = dict(wins=wins, ties=len(pairs)-wins-len(losses), losses=len(losses),
                  control_over_selected=sum(b for a, b in pairs.values()) / sum(a for a, b in pairs.values()))
    for metric in ("relative", "absolute"):
        def score(name):
            a, b = pairs[name]
            return Fraction(a, b) if metric == "relative" else a-b
        name = max(losses, key=score, default=None)
        worst = None
        if name is not None:
            a, b = pairs[name]
            worst = dict(job=name, selected_twice_ns=a, control_twice_ns=b,
                         selected_over_control=a/b, extra_twice_ns=a-b)
        result["worst_" + metric] = worst
    return result


def comparison(rows, selected, controls, target):
    totals = {m: sum(row[m] for row in rows.values()) for m in next(iter(rows.values()))}
    best = min(controls, key=totals.get)
    perfect = sum(min(row[m] for m in controls) for row in rows.values())
    speeds = {m: compare(rows, selected, m) for m in totals if m != selected}
    return dict(twice_ns=totals, best_fixed=best, hindsight_twice_ns=perfect,
                hindsight_over_selected=perfect/totals[selected], versus=speeds,
                at_threshold=Fraction(totals[best], totals[selected]) >= target,
                pairs_at_least_1_20=5*totals["Pairs"] >= 6*totals[selected])


def work(manifest, portable, n):
    jobs = [job for job in portable["jobs"] if job["n"] == n]
    tied = sum(j["tied"] for j in jobs)
    calls = {m: sum(j["calls"][m][1] for j in jobs) if m not in NATIVE else tied
             for m in manifest["methods"]}
    return dict(jobs=len(jobs), input_rows=n * len(jobs), outputs=sum(j["returned"] for j in jobs),
                tied_rows=tied, secondary_calls=calls)


def audit(folder, *, change=None):
    folder = Path(folder)
    cache = {}

    def data(study, filename):
        # All names below are reconstructed here, independent of the input JSON.
        file = (folder / study / filename).resolve()
        if file not in cache:
            body = file.read_bytes()
            if change and change[:2] == (study, filename):
                values = json.loads(body)
                change[2](values)
                body = json.dumps(values).encode()
            cache[file] = body
        return cache[file]

    def read(study, filename):
        return json.loads(data(study, filename), object_pairs_hook=unique)

    def fingerprints(study, names):
        return {f: sha256(data(study, f)).hexdigest() for f in names}

    reserved = read(PORT, "reserved.json")
    unsampled = {letter: "cases/confirmation/" + letter + ".py" for _, letter in split(TEST)}
    needed = fingerprints(PORT, unsampled.values())
    require(reserved == {name: needed[path] for name, path in unsampled.items()}, "held files")
    eligible = read(PORT, "eligible.json")
    require(set(eligible) == set(BASE + ENTRIES), "eligibility roster")
    for name, info in eligible.items():
        path = "controls.py" if name in BASE else "entries/" + name + "/candidate.py"
        require(info["digest"] == fingerprints(PORT, [path])[path], "eligibility " + name)
        passed = info["passed"]
        require([passed[k] for k in ("cases", "rows", "outputs", "tied_rows", "invalid_cases")]
                == [3417, 128784, 72114, 63267, 0], "qualification " + name)
    modules = {}
    for version, build in BUILDS.items():
        info = read(COMP, f"modules{version}.json")
        require(info["python"] == build and info["sources"] == fingerprints(COMP, CODE),
                version + " module sources")
        modules[version] = info["modules"]
        require(set(modules[version]) == set(NATIVE), version + " modules")
        for method in NATIVE:
            require(digest(info["modules"][method]), version + " module digest")
            require(info["tests"][method] == dict(cases=3823, rows=139829, outputs=77579,
                    primary_calls=128764, secondary_calls=69095, tied_rows=69095, invalid_cases=12),
                    version + " native qualification")

    study_results = {}
    portable = {}
    dc = None
    observations = 0
    for study in (PORT, COMP):
        native = study == COMP
        controls = BASE + [dc] if native else BASE
        target = Fraction(5, 4) if native else Fraction(11, 10)
        candidates = NATIVE if native else ENTRIES
        report = {}
        choice = read(study, "choice.json")
        for stage in STAGES:
            methods = controls + (candidates if native or stage == DEV else [choice["selected"]])
            file = stage + ".json"
            manifest = read(study, file)
            label = study + "/" + stage
            require(manifest["stage"] == stage and manifest["methods"] == methods, label + " methods")
            jobs = [(i, name, size) for i, name in split(stage) for size in SIZES]
            require(len(manifest["jobs"]) == len(jobs), label + " split size")
            if native:
                sources = CODE + ["modules313.json", "modules315.json", "../ties/choice.json",
                                  "../ties/" + file, "../ties/reserved.json"]
            else:
                portable[stage] = manifest
                names = [name for _, name in split(stage)]
                require(list(manifest["cases"]) == names, label + " split")
                sources = ["PLAN.md", "driver.py", "controls.py", "qualify.py", "oracle.py",
                           "eligible.json"] + [f"entries/{m}/candidate.py" for m in methods[5:]]
                sources += [f"cases/{stage}/{name}.py" for name in names]
            if stage == TEST:
                sources += ["choice.json"] + DEV_FILES
            for idx, (i, name, n) in enumerate(jobs):
                job = manifest["jobs"][idx]
                where = f"{label} {name}/{n}"
                require((job["letter"], job["n"]) == (name, n), where + " order")
                require(job["rounds"] == schedule(study, stage, i, n, methods), where + " schedule")
                if native:
                    ref = portable[stage]["jobs"][idx]
                    require(job["required"] == [n, ref["tied"]], where + " tied group work")
                else:
                    check_job(job, i, methods, where)
            require(manifest["sources"] == fingerprints(study, sources), label + " sources")
            recorded = {}
            for version, build in BUILDS.items():
                filename = stage + version + ".json"
                raw = read(study, filename)
                column = label + "/" + version
                require(raw["manifest"] == fingerprints(study, [file])[file], column + " manifest")
                require((raw["python"], raw["os"], raw["cpu"], raw["release"], raw["nice"]) ==
                        (build, "Darwin", "arm64", "27.3.0", 12), column + " environment")
                if native:
                    require(raw["modules"] == modules[version], column + " binary identities")
                else:
                    require(raw["stage"] == stage, column + " stage")
                recorded[version] = extract(raw, manifest, column)
                if stage == TEST:
                    require(fingerprints(study, [filename])[filename] == ROOTS[study, version],
                            column + " final recording changed")
            count = len(BUILDS) * sum(len(j["rounds"]) * len(methods) for j in manifest["jobs"])
            observations += count
            report[stage] = dict(observations=count,
                                 work={n: work(manifest, portable[stage], n) for n in SIZES})
            columns = [(v, n) for v in BUILDS for n in SIZES]
            if stage == DEV:
                totals = {m: [sum(job[m] for job in recorded[v][n].values()) for v, n in columns]
                          for m in methods}
                # The Pairs denominators and fourth root are common to every entry.
                order = sorted(candidates, key=lambda m: (prod(totals[m]), m))
                selected = order[0]
                if not native:
                    dc = selected
                    require(choice["order"] == order, label + " candidate order")
                require(choice["sources"] == fingerprints(study, DEV_FILES), label + " choice inputs")
                require(choice["columns"] == [f"{v}/{n}" for v, n in columns], label + " columns")
                require(choice["twice_ns"] == totals, label + " development medians")
                require(choice["selected"] == selected, label + " selection")
                report["selected"] = selected
                report[stage].update(order=order, twice_ns=totals, columns=choice["columns"])
            else:
                comparisons = {f"{v}/{n}": comparison(recorded[v][n], selected, controls, target)
                               for v, n in columns}
                report[stage]["comparisons"] = comparisons
                report["threshold"] = float(target)
                report["passed"] = all(comparisons[v + "/4096"]["at_threshold"] for v in BUILDS)
                if not native:
                    report["pairs_passed"] = all(comparisons[v + "/4096"]["pairs_at_least_1_20"]
                                                 for v in BUILDS)
        study_results[study] = report
    return dict(files=len(cache), observations=observations, studies=study_results)


def challenge(folder):
    """Reject altered fields in memory, including plausible positive timings."""
    def patch(path, value):
        def change(obj):
            for field in path[:-1]:
                obj = obj[field]
            obj[path[-1]] = value
        return change

    tests = [
        (PORT, "development.json", ["jobs", 0, "seed"], 0, "seed"),
        (PORT, "development.json", ["jobs", 0, "rounds", 2, 0], "Pairs", "schedule"),
        (PORT, "development313.json", ["data", 0, 2, 0, 0], True, "invalid time"),
        (PORT, "choice.json", ["twice_ns", "DC", 0], 1, "development medians"),
        (PORT, "choice.json", ["selected"], "DA", "selection"),
        (PORT, "confirmation.json", ["jobs", 0, "calls", "DC", 1], 0, "callback budget"),
        (PORT, "confirmation315.json", ["data", 0, 2, 0, 0], 1, "recording changed"),
        (COMP, "development.json", ["sources", "../ties/reserved.json"], "a"*64, "sources"),
        (COMP, "choice.json", ["selected"], "Radix", "selection"),
        (COMP, "confirmation.json", ["jobs", 0, "required", 1], 11, "tied group work"),
        (COMP, "confirmation313.json", ["modules", "Chains"], "a"*64, "binary identities"),
        (COMP, "confirmation315.json", ["data", 0, 2, 0, 0], 2, "recording changed"),
    ]
    for study, file, path, value, expected in tests:
        try:
            audit(folder, change=(study, file, patch(path, value)))
        except ValueError as e:
            if expected not in str(e):
                raise
        else:
            raise ValueError(f"accepted changed {study}/{file} {path}")
    return len(tests)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "--self-test"):
        raise SystemExit("Usage: python3 -IBS audit.py benchmarks/accelerator [--self-test]")
    result = audit(sys.argv[1])
    if len(sys.argv) == 3:
        result["rejected_changes"] = challenge(sys.argv[1])
    print(json.dumps(result, indent=2, sort_keys=True))
