"""Select on CPython 3.13 development only. Lock selection before generating transfer cases."""
import argparse
import gc
from itertools import chain
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import contest as q
from contest import bulk, e, t

SCHEMA = "interval-next-v1"
PANEL = ("Direct", "Basic", "Family", "Generic", "Selected")
STAGES = ("development", "test")
VERSIONS = ("3.13", "3.15")


def order(key, methods, stage):
    rows = [list(methods)]
    if stage == "development":
        for block in range(2):
            forward = sorted(methods, key=lambda m: t.digest(f"{key}/{block}/{m}".encode()))
            rows.extend((forward, forward[::-1]))
    else:
        t.need(tuple(methods) == PANEL, "transfer methods")
        starts = sorted(range(5), key=lambda j: t.digest(f"{key}/{j}".encode()))
        for j in starts:
            rows.append([PANEL[(j + d) % 5] for d in (0, 1, 4, 2, 3)])
        rows.extend([r[::-1] for r in rows[1:]])
    return rows


def exercise(key, stage, methods, sample, stamps, timed):
    if not timed:
        for m, make in methods.items():
            try:
                q.check_call(make, sample, stamps)
            except Exception as exc:
                raise ValueError((key, m, "untimed call")) from exc
        return {}
    schedule = order(key, methods, stage)
    warm, ns = {}, {m: [] for m in methods}
    gc.collect()
    for i, names in enumerate(schedule):
        for name in names:
            try:
                pair, held = bulk.timed(methods[name], *sample)
                e.compare(held, stamps, bulk.stamp, (key, name, i))
                del held
            except Exception as exc:
                raise ValueError((key, name, "inconsistent recorded call", i)) from exc
            if i:
                ns[name].append(pair)
            else:
                warm[name] = pair
    return dict(order=schedule, ns=ns, warmup_ns=warm)


def timing_fields(row, key, stage, methods):
    schedule = order(key, methods, stage)
    ns, warm = row["ns"], row["warmup_ns"]
    t.need(row["order"] == schedule and type(ns) is type(warm) is dict
           and set(ns) == set(warm) == set(methods), (key, "schedule"))
    for name in methods:
        t.need(type(ns[name]) is list and len(ns[name]) + 1 == len(schedule), (key, name, "passes"))
        for pair in (warm[name], *ns[name]):
            t.need(type(pair) is list and len(pair) == 2 and all(type(v) is int for v in pair)
                   and 0 < pair[1] <= pair[0], (key, name, "clock"))


def original_panel(version, make):
    """Access prior test data only on the locked transfer path."""
    old = t.module(q.ROOT, "compare.py")
    original_pins = old.frozen()
    refs = [(study, old.prior(study, "test", version)) for study in old.studies()]
    links = {study.name: link for study, (_, link) in refs}

    def streams():
        adapters = q.adapted(make) if make is not None else None
        for study, (previous, link) in refs:
            group = study.name
            if adapters is None:
                for key in link["sequence"]:
                    saved = previous["cases"][key]
                    yield f"{group}/{key}", {k: saved[k] for k in old.INFO}, None, None, None
                continue
            controls = old.factories(study, link["choice"])
            methods = dict(Direct=controls["Direct"], Basic=controls["Basic"], Family=controls["Chosen"],
                           Generic=controls["Generic"], Selected=adapters[group])
            keys = []
            for name, sample, _ in study.streams("test"):
                key = f"{group}/{name}"
                keys.append(name)
                info, stamps = study.prepare(sample, "test")
                old.matches(info, previous["cases"][name], key)
                yield key, info, sample, stamps, methods
            t.need(keys == link["sequence"], "prior stream order")

    return dict(interval=t.fingerprint(original_pins), groups=links), streams()


def extra_panel(make):
    import extra
    for group, name, sample in extra.streams():
        key = f"{group}/{name}"
        info, stamps = q.evidence(sample, extra.oracle(group, sample))
        methods = extra.methods(group, q.Base, make) if make is not None else None
        yield key, info, sample, stamps, methods


def panel(version, make):
    reference, original = original_panel(version, make)
    return reference, chain(original, extra_panel(make))


def inputs():
    return (e.unseal(t.read(HERE / "sources.json")),
            e.unseal(t.read(HERE / "eligibility.json")))


def study(base, manifest, checked):
    codes, fixtures = q.eligible(base, manifest, checked)
    return dict(schema=SCHEMA, sources=t.fingerprint(manifest), eligibility=t.fingerprint(checked)), \
        codes, fixtures


def training_panel(base, codes, checked, fixtures, timed):
    by_code = {}
    if timed:
        by_code["Generic"] = q.adapted(q.Base)
        for code in codes:
            make = q.candidate(base, code, checked["slots"][code]["sha256"])
            by_code[code] = q.adapted(make)
    for key, (sample, info, stamps) in fixtures.items():
        family = key.split("/")[0]
        yield key, info, sample, stamps, {m: groups[family] for m, groups in by_code.items()}


def select(data, base, manifest, checked):
    verify(data, base, manifest, checked, False, "development")
    return q.choice(data, checked)


def locked(base, manifest, checked):
    development = t.read(HERE / "development-313.json")
    choice = e.unseal(t.read(HERE / "choice.json"))
    bulk.exact(choice, select(development, base, manifest, checked), "selection differs")
    return choice


def dataset(stage, version, base, manifest, checked, execute):
    header, codes, fixtures = study(base, manifest, checked)
    if stage == "development":
        t.need(version == "3.13", "development measurement requires CPython 3.13")
        methods = ["Generic", *codes]
        rows = training_panel(base, codes, checked, fixtures, execute)
        pick = links = None
    else:
        t.need(stage == "test" and version in VERSIONS, "transfer runtime")
        # No import of the extra workloads, prior test files or test factories before this gate.
        pick = locked(base, manifest, checked)
        make = q.candidate(base, pick["selected"], pick["sha256"]) if execute else None
        links, rows = panel(version, make)
        methods = list(PANEL)
    return dict(**header, stage=stage, methods=methods, choice=pick, reference=links), rows


def dimensions(stage, sequence):
    expected = {"sets": 3, "runs": 3, "lookups": 3} if stage == "development" else {
        "sets": 22, "runs": 22, "lookups": 22, "ledger": 6, "affine": 6}
    observed = {group: sum(k.startswith(group + "/") for k in sequence) for group in expected}
    t.need(observed == expected and sum(expected.values()) == len(sequence) == len(set(sequence)),
           "stream inventory")


def collect(stage, base, manifest, checked, runtime, timed=True):
    version = runtime["python"].rsplit(".", 1)[0]
    meta, streams = dataset(stage, version, base, manifest, checked, True)
    cases = {}
    for key, info, sample, stamps, methods in streams:
        t.need(key not in cases and list(methods) == meta["methods"], "factory order")
        times = exercise(key, stage, methods, sample, stamps, timed)
        if timed:
            timing_fields(times, key, stage, meta["methods"])
        t.need(bulk.signature(sample) == info["input"], (key, "input changed"))
        cases[key] = dict(info=info, **times)
        print(key, "complete", file=sys.stderr, flush=True)
    dimensions(stage, list(cases))
    q.unchanged(base, manifest)
    return e.seal(dict(meta=meta, stage=stage, runtime=runtime, methods=meta["methods"],
                       sequence=list(cases), cases=cases))


def verify(data, base, manifest, checked, replay=False, required=None):
    rec = e.unseal(data)
    t.need(set(rec) == {"meta", "stage", "runtime", "methods", "sequence", "cases"}, "record fields")
    e.check_platform(rec["runtime"])
    stage, version = rec["stage"], rec["runtime"]["python"].rsplit(".", 1)[0]
    t.need(stage in STAGES and (required is None or stage == required), "unexpected stage")
    if replay and stage == "development":
        bulk.exact(checked, q.preflight(base, manifest), "qualification changed")
    meta, streams = dataset(stage, version, base, manifest, checked, replay and stage == "test")
    bulk.exact(meta, rec["meta"], "metadata")
    bulk.exact(meta["methods"], rec["methods"], "method names")
    names = []
    for key, info, sample, stamps, methods in streams:
        names.append(key)
        row = rec["cases"][key]
        t.need(set(row) == {"info", "ns", "warmup_ns", "order"}, key + " fields")
        bulk.exact(info, row["info"], key + " evidence")
        timing_fields(row, key, stage, rec["methods"])
        if replay and stage == "test":
            exercise(key, stage, methods, sample, stamps, False)
            t.need(bulk.signature(sample) == info["input"], (key, "input changed"))
    dimensions(stage, names)
    t.need(names == rec["sequence"] and set(names) == set(rec["cases"]), "stream sequence")
    q.unchanged(base, manifest)
    return rec


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--freeze", action="store_true")
    action.add_argument("--choose", type=Path)
    for flag in ("check", "measure"):
        action.add_argument("--"+flag, choices=STAGES)
    for flag in ("verify", "replay"):
        action.add_argument("--"+flag, nargs="+", type=Path)
    parser.add_argument("--held-directory", type=Path, default=HERE)
    parser.add_argument("--failures", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if (not __debug__ or bool(args.measure or args.choose) != bool(args.out)
            or (args.out and args.out.exists()) or (args.failures and not args.freeze)):
        parser.error("use fresh --out for --measure and --choose, and --failures only at --freeze")
    base = args.held_directory.resolve()
    if args.freeze:
        t.need(base.is_dir(), "expected a candidate root")
        manifest = q.freeze(base, t.read(args.failures) if args.failures else {})
        t.save(HERE / "sources.json", e.seal(manifest))
        print("Frozen", t.fingerprint(manifest))
        return
    if args.check == "development":
        manifest = e.unseal(t.read(HERE / "sources.json"))
        checked = q.preflight(base, manifest)
        t.save(HERE / "eligibility.json", e.seal(checked))
        for code, entry in checked["slots"].items():
            print(code, entry["status"], entry["reason"])
        return
    manifest, checked = inputs()
    if args.measure:
        result = collect(args.measure, base, manifest, checked, e.platform_info())
        verify(result, base, manifest, checked)
        t.save(args.out, result)
        print(args.out.name, result["sha256"])
    elif args.check:
        collect("test", base, manifest, checked, {"python": "3.13.0"}, False)
    elif args.choose:
        data = t.read(args.choose)
        verify(data, base, manifest, checked, True, "development")
        result = q.choice(data, checked)
        t.save(args.out, e.seal(result))
        print("Selected", result["selected"], t.fingerprint(result))
    else:
        for path in args.verify or args.replay:
            verify(t.read(path), base, manifest, checked, bool(args.replay))
            print("Replayed" if args.replay else "Verified", path.name)


if __name__ == "__main__":
    main()
