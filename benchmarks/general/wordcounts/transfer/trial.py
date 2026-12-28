"""Closed development selection, then a single transfer with no substitution."""
import argparse
import gc
import math
from pathlib import Path
import re
import sys
from time import perf_counter_ns as tick

sys.path.insert(0, str(Path(__file__).resolve().parent))
import records as r
import samples as s
from samples import require

GROUPS = ("development", "test")
DEV = ("history", "patch", "log", "poll", "replace", "form")
CHECK = {"development": "eligible.json", "test": "checked.json"}


def fresh(sample):
    # Avoid passing bytes whose Python hashes were already computed for the oracle.
    v, k, docs = sample
    return (tuple(memoryview(x).tobytes() for x in v), k,
            tuple(memoryview(x).tobytes() for x in docs))


def run(make, sample, expected, clock=False):
    vocab, k, docs = fresh(sample)
    stream = iter(docs)
    if clock:
        start = tick()
    fn = make(vocab, k)
    first = fn(next(stream))
    if clock:
        one = tick()
    replies = [first]
    for doc in stream:
        replies.append(fn(doc))
    del fn
    if clock:
        end = tick()
    for reply, answer in zip(replies, expected, strict=True):
        s.verify_reply(reply, answer)
    if clock:
        require(start < one <= end, "clock resolution")
        return [one - start, end - start]


def problem(where, exc):
    detail = str(exc) if type(exc) is s.Violation else type(exc).__name__
    return f"{where} / {detail}"


def baseline():
    m = r.module(r.HERE / "../controls.py", "controls")
    return dict(Direct=m.direct, Split=m.split, Package=m.package)


def extra(args, name):
    if name == "Known":
        return r.module(r.HERE / "../incremental.py", "known").make
    return r.module(r.slot(args, name), name).make


def dev_samples():
    h = r.module(r.HERE / r.HISTORY, "history")
    for key, sample in s.development(h.snapshots):
        s.check_input(sample, False)
        yield key, sample, s.reference(sample)


def held_samples(args, code):
    m = r.module(r.slot(args, code), code)
    label = m.label()
    require(type(label) is str and re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", label),
            "invalid label")
    inputs, rows = set(), []
    for seed in s.SEEDS:
        cases = m.cases(seed)
        require(type(cases) is dict and set(cases) == set(s.PROFILES), "profiles")
        for profile in s.PROFILES:
            sample = cases[profile]
            s.check_input(sample, True)
            require(sample not in inputs, "identical cases or seeds")
            inputs.add(sample)
            rows.append((f"{code}/{seed}/{profile}", sample, s.reference(sample)))
    return label, rows


def check_development(args, sources):
    bad = r.absent(sources, r.ENTRIES)
    samples = list(dev_samples())
    controls = baseline()
    for name in r.BASE + ("Known",) + r.ENTRIES:
        if name in bad:
            continue
        where = "import"
        try:
            make = controls[name] if name in r.BASE else extra(args, name)
            where = "interleaving"
            s.probe(make)
            for where, sample, expected in samples:
                run(make, sample, expected)
        except Exception as exc:
            if name in r.BASE:
                raise
            bad[name] = problem(where, exc)
    rows = {key: s.fingerprint(sample, expected) for key, sample, expected in samples}
    return dict(group="development", sources=r.digest(sources), failed=bad, cases=rows)


def factories(args, check):
    methods = baseline()
    for name in ("Known",) + r.ENTRIES:
        if name in check["failed"]:
            continue
        if check["group"] == "development" or name in ("Known", check["winner"]):
            methods[name] = extra(args, name)
    return methods


def check_test(args, sources, choice):
    bad = r.absent(sources, r.STREAMS)
    if choice["known_error"]:
        bad["Known"] = choice["known_error"]
    check = dict(group="test", sources=r.digest(sources), choice=r.digest(choice),
                 winner=choice["winner"], failed=bad, labels={}, cases={}, errors={})
    methods = factories(args, check)
    for code in r.STREAMS:
        if code in bad:
            continue
        try:
            label, samples = held_samples(args, code)
            require((label, samples) == held_samples(args, code), "unstable stream")
        except Exception as exc:
            bad[code] = problem("stream", exc)
            continue
        check["labels"][code] = label
        for key, sample, answers in samples:
            check["cases"][key] = s.fingerprint(sample, answers)
            for name, make in methods.items():
                try:
                    run(make, sample, answers)
                except Exception as exc:
                    if name in r.BASE:
                        raise
                    check["errors"].setdefault(key, {})[name] = problem("reply", exc)
    return check


def methods_for(check, key):
    failed = check["failed"].keys() | check.get("errors", {}).get(key, {}).keys()
    candidates = r.ENTRIES if check["group"] == "development" else (check["winner"],)
    return [m for m in r.BASE + ("Known",) + candidates if m not in failed]


def keys(check, part=0):
    if check["group"] == "development":
        require(part == 0, "development cannot be split")
        return list(DEV)
    return [f"{code}/{seed}/{profile}" for code in r.applications(part)
            if code not in check["failed"] for seed in s.SEEDS for profile in s.PROFILES]


def reasons(d, allowed):
    require(type(d) is dict and d.keys() <= set(allowed)
            and all(type(x) is str and x for x in d.values()), "invalid failures")


def validate_check(check, sources, group, choice=None):
    require(check["group"] == group and check["sources"] == r.digest(sources), "check identity")
    test = group == "test"
    codes = r.STREAMS if test else r.ENTRIES
    reasons(check["failed"], codes + ("Known",))
    require(r.absent(sources, codes).items() <= check["failed"].items(), "missing exclusions")
    require(set(check["cases"]) == set(keys(check)), "incomplete cases")
    if test:
        require(check["winner"] == choice["winner"] and check["choice"] == r.digest(choice)
                and check["failed"].get("Known") == choice["known_error"], "selection drift")
        require(set(check["labels"]) == set(codes) - check["failed"].keys()
                and all(type(x) is str and re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", x)
                        for x in check["labels"].values()), "application labels")
        require(check["errors"].keys() <= check["cases"].keys(), "unknown error")
        for d in check["errors"].values():
            reasons(d, (choice["winner"], "Known"))
    for meta in check["cases"].values():
        require(all(type(meta[f]) is int for f in ("tokens", "k", "documents",
                                                  "bytes", "rank_changes"))
                and 1 <= meta["k"] <= meta["tokens"]
                and 0 <= meta["rank_changes"] < meta["documents"]
                and meta["bytes"] >= 0 and r.hash_text(meta["source"])
                and r.hash_text(meta["ranks"]), "bad input metadata")
        if test:
            require(16 <= meta["tokens"] <= 768 and 20 <= meta["documents"] <= 44
                    and 60000 <= meta["bytes"] <= 650000, "held size limits")


def inputs(args, check, part):
    if check["group"] == "development":
        yield from dev_samples()
        return
    for code in r.applications(part):
        if code not in check["failed"]:
            label, rows = held_samples(args, code)
            require(label == check["labels"][code], "label drift")
            yield from rows


def measure(args, check, part):
    env = r.runtime()
    group = check["group"]
    require(group == "test" or env["python"][:2] == [3, 13], "development requires 3.13")
    todo = keys(check, part)
    methods = factories(args, check)
    rows = {}
    for key, sample, expected in inputs(args, check, part):
        require(s.fingerprint(sample, expected) == check["cases"][key], "input or oracle drift")
        warm, *passes = r.orders(group, key, methods_for(check, key))
        gc.collect()
        for name in warm:
            run(methods[name], sample, expected)
        rounds = []
        for order in passes:
            row = []
            for name in order:
                gc.collect(0)
                pair = run(methods[name], sample, expected, True)
                row.append([name, *pair])
            rounds.append(row)
        rows[key] = dict(warm=warm, rounds=rounds)
    require(list(rows) == todo, "generated order")
    return dict(group=group, audit=r.digest(check), runtime=env, part=part, rows=rows)


def verify(data, check):
    group = check["group"]
    require(data["group"] == group and data["audit"] == r.digest(check), "clock identity")
    env = data["runtime"]
    py = env["python"]
    require(type(py) is list and len(py) == 3 and all(type(x) is int and x >= 0 for x in py)
            and py[:2] in ([3, 13], [3, 15]) and (group == "test" or py[1] == 13)
            and all(type(env[f]) is str and env[f] for f in ("os", "arch"))
            and env["hashseed"] == r.HASHSEED, "runtime")
    require(type(data["part"]) is int and set(data["rows"]) == set(keys(check, data["part"])),
            "case coverage")
    for key, row in data["rows"].items():
        warm, *passes = r.orders(group, key, methods_for(check, key))
        require(row["warm"] == warm, "warm order")
        for order, results in zip(passes, row["rounds"], strict=True):
            for name, (actual, first, total) in zip(order, results, strict=True):
                require(name == actual and type(first) is int and type(total) is int
                        and 0 < first <= total, "order or duration")


def medians(data, key, component=2):
    values = {}
    for row in data["rows"][key]["rounds"]:
        for result in row:
            values.setdefault(result[0], []).append(result[component])
    return {m: r.median2(t) for m, t in values.items()}


def choose(data, check):
    require(check["group"] == "development", "wrong selection panel")
    verify(data, check)
    pairs = [medians(data, key) for key in keys(check)]
    products = {name: math.prod(pair[name] for pair in pairs)
                for name in r.ENTRIES if name not in check["failed"]}
    require(products, "no eligible entry")
    winner = min(products, key=products.get)
    return dict(winner=winner, products=products, known_error=check["failed"].get("Known"),
                development=r.digest(data), audit=r.digest(check))


def join(records, check):
    require(check["group"] == "test" and sorted(d["part"] for d in records) == list(range(1, 7)),
            "need exactly six different transfer parts")
    result = dict(records[0], part=0, rows={})
    for data in records:
        verify(data, check)
        require(data["runtime"] == result["runtime"], "mixed runtimes")
        result["rows"].update(data["rows"])
    verify(result, check)
    return result


def open_study(args, group, create=False, replay=False):
    def read(name):
        return r.load(args.records / name)

    sources = read("sources.json")
    r.verify_sources(args, sources)
    choice = None
    if group == "test":
        dev = read(CHECK["development"])
        validate_check(dev, sources, "development")
        choice = read("choice.json")
        require(r.encode(choice) == r.encode(choose(read("development-313.json"), dev)),
                "publish the exact development choice first")
        r.verify_sources(args, sources, True)
    if not create:
        check = read(CHECK[group])
        validate_check(check, sources, group, choice)
    if create or replay:
        actual = (check_development(args, sources) if group == "development"
                  else check_test(args, sources, choice))
        validate_check(actual, sources, group, choice)
        if create:
            return actual
        require(r.encode(actual) == r.encode(check), "replay disagrees with audit")
    return check


def locations(ap):
    ap.add_argument("--records", type=Path, default=r.HERE)
    ap.add_argument("--entries", type=Path, default=r.HERE / "entries")
    ap.add_argument("--streams", type=Path, default=r.HERE / "streams")


def parser():
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--freeze", action="store_true")
    g.add_argument("--check", choices=GROUPS)
    g.add_argument("--measure", choices=GROUPS)
    g.add_argument("--choose", type=Path)
    g.add_argument("--join", nargs="+", type=Path)
    g.add_argument("--verify", nargs="+", type=Path)
    g.add_argument("--replay", nargs="+", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--part", type=int, choices=range(1, 7), default=0)
    locations(ap)
    ap.add_argument("--failures", type=Path, help="before freezing, public reason strings by code")
    return ap


def main(argv=None):
    ap = parser()
    args = ap.parse_args(argv)
    if (args.measure or args.join) and not args.out:
        ap.error("measurement and joining require --out")
    if args.part and args.measure != "test":
        ap.error("--part requires --measure test")
    if args.failures and not args.freeze:
        ap.error("--failures requires --freeze")
    if args.out and args.out.exists():
        ap.error("output exists")
    if args.freeze:
        r.save(args.out or args.records / "sources.json", r.freeze(args))
    elif args.check:
        check = open_study(args, args.check, True)
        r.save(args.out or args.records / CHECK[args.check], check)
        print("cases", len(check["cases"]), "excluded", check["failed"],
              "answer failures", check.get("errors", {}))
    elif args.measure:
        check = open_study(args, args.measure)
        data = measure(args, check, args.part)
        verify(data, check)
        r.save(args.out, data)
    elif args.choose:
        check = open_study(args, "development")
        choice = choose(r.load(args.choose), check)
        r.save(args.out or args.records / "choice.json", choice)
        print("selected", choice["winner"])
    elif args.join:
        check = open_study(args, "test")
        r.save(args.out, join([r.load(p) for p in args.join], check))
    else:
        checked = {}
        for path in args.verify or args.replay:
            data = r.load(path)
            group = data["group"]
            require(group in GROUPS, "timing record required")
            if group not in checked:
                checked[group] = open_study(args, group, replay=bool(args.replay))
            verify(data, checked[group])
            print("verified", path.name, r.digest(data))


if __name__ == "__main__":
    main()
