"""Paired whole jobs and deterministic replay of the package's calibration decisions."""
import gc
from hashlib import sha256
from itertools import count
import json

from cases import expected, functions, make

ARMS = ("Reference", "Live", "Reload", "Retune")
NAMES = ("reference", "accelerated")
OPTIONS = dict(rounds=4, min_gain=10, max_loss=20)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def stamp(value):
    return sha256(ascii(value).encode("ascii")).hexdigest()


def describe(case):
    records = []
    for training in (True, False):
        for data in make(case, training):
            value = expected(case, data)
            records.append(dict(training=training, input=stamp(data), answer=stamp(value),
                                label=case.group(data) if case.group else None))
    need(len({r["input"] for r in records}) == len(records), "duplicate job")
    return dict(revision=case.revision, train=list(case.train), held=list(case.held), jobs=records)


def schedule(name, index):
    def order(role, rows):
        return sorted(rows, key=lambda row: stamp((name, index, role, row)))
    labels = order("labels", ARMS)
    rows = [[labels[(i+d) % 4] for d in (0, 1, 3, 2)] for i in range(4)]
    return [order("warm", ARMS), *order("passes", rows)]


def twice(values):
    a = sorted(values)
    return a[(len(a)-1)//2] + a[len(a)//2]


def check(result, wanted):
    need(type(result) is type(wanted) and result == wanted and
         (type(result) is bytes or all(type(row) is tuple and all(type(x) is int for x in row)
                                       for row in result)), "different answer")


def receipt(plan):
    return dict(elapsed=plan.elapsed_ns, choices=[list(row) for row in plan.decisions],
                log=[[i, group, name, list(times)] for i, group, name, times in plan.timings])


def tape(record):
    """Two active methods alternate. Account for all remaining overhead at the end."""
    now = 0
    yield now
    for i in range(len(record["log"])//2):
        for step in range(4):
            for j in ((i+step) % 2, (i+step+1) % 2):
                yield now
                now += record["log"][2*i+j][3][step]
                yield now
    yield record["elapsed"]


def duration(x):
    return type(x) is int and 0 < x < 2**63


def check_fit(fit, labels, total):
    log = fit["log"]
    need(set(fit) == {"elapsed", "choices", "log"} and type(log) is list
         and len(log) == len(labels)*2 and duration(fit["elapsed"]), "fit fields")
    groups, charged = {}, 0
    for i, label in enumerate(labels):
        pair = []
        for j, method in enumerate(NAMES):
            row = log[2*i+j]
            need(len(row) == 4 and type(row[0]) is int and row[:3] == [i, label, method]
                 and type(row[3]) is list and len(row[3]) == 4 and all(map(duration, row[3])),
                 "calibration sample")
            pair.append(twice(row[3]))
            charged += sum(row[3])
        groups.setdefault(label, []).append(pair)
    choices = []
    for label, pairs in groups.items():
        selected = (100*sum(y for _, y in pairs) <= 90*sum(x for x, _ in pairs)
                    and all(100*y <= 120*x for x, y in pairs))
        choices.append([label, NAMES[int(selected)]])
    need(charged <= fit["elapsed"] <= total and choices == fit["choices"], "choice or fit cost")
    return choices


def validate(case, meta, record):
    need(set(record) == {"prepare", "fit", "initial", "profile", "capture", "probes", "jobs"}
         and all(duration(record[k]) for k in ("prepare", "fit", "capture")), "first setup")
    labels = [job["label"] for job in meta["jobs"] if job["training"]]
    choices = check_fit(record["initial"], labels, record["fit"])
    payload = dict(format="speedups.profile.1", revision=case.revision,
                   grouped=bool(case.group), choices=choices)
    need(record["profile"] == json.dumps(payload, separators=(",", ":")), "different profile bytes")
    probes = record["probes"]
    need(set(probes) == {"save", "load"} and all(type(v) is list and len(v) == 8
         and all(map(duration, v)) for v in probes.values()), "setup probes")
    need(len(record["jobs"]) == len(case.held), "held coverage")
    for index, job in enumerate(record["jobs"]):
        need(set(job) == {"order", "rows"} and job["order"] == schedule(case.name, index)
             and len(job["rows"]) == 5, "held order")
        for order, row in zip(job["order"], job["rows"]):
            ns = row["ns"]
            need(set(row) == {"ns", "release", "retune"} and len(ns) == 4
                 and all(map(duration, ns)) and set(row["release"]) == {"Reload", "Retune"}
                 and all(type(n) is int and 0 <= n < 2**63 for n in row["release"].values()),
                 "held timing")
            check_fit(row["retune"], labels, ns[order.index("Retune")])


def run(case, factory, tuner, *, clock=None, replay=None):
    """Use the public API for measurement. Replay supplies the pinned selector's clock."""
    tick = clock if clock is not None else lambda: 0
    reference, accelerated = functions(case, factory)
    group, revision = case.group, case.revision
    gc.collect(0)
    start = tick()
    samples = make(case, True)
    prepare = tick()-start
    for item in samples:
        answer = expected(case, item)
        check(reference(item), answer)
        check(accelerated(item), answer)

    def fit(saved):
        if clock is not None:
            return factory().tune(reference, {"accelerated": accelerated}, samples,
                                  group=group, **OPTIONS)
        ticks = tape(saved) if saved else count()
        plan = tuner(reference, {"accelerated": accelerated}, samples,
                     group=group, verify=False, clock=ticks.__next__, **OPTIONS)
        if saved:
            need(next(ticks, None) is None and receipt(plan) == saved, "different calibration")
        return plan

    gc.collect(0)
    start = tick()
    live = fit(replay["initial"] if replay else None)
    first = tick()-start
    start = tick()
    raw = live.profile(revision)
    capture = tick()-start
    need(type(raw) is bytes and (not replay or raw == replay["profile"].encode("ascii")),
         "unstable initial profile")
    if replay:
        raw = replay["profile"].encode("ascii")

    def reload():
        return factory().restore(reference, {"accelerated": accelerated}, raw,
                                 revision=revision, group=group)

    def restored(other):
        need(other.decisions == live.decisions and other.timings == () and other.elapsed_ns == 0
             and other.profile(revision) == raw, "different restore")

    probes = {"save": [], "load": []}
    for i in range(8):
        for name in (("save", "load") if i % 2 == 0 else ("load", "save")):
            gc.collect(0)
            if name == "save":
                start = tick()
                data = live.profile(revision)
                probes[name].append(tick()-start)
                need(data == raw, "different capture")
                del data
            else:
                start = tick()
                other = reload()
                probes[name].append(tick()-start)
                restored(other)
                del other

    jobs = []
    for i, item in enumerate(make(case, False)):
        wanted = expected(case, item)
        check(accelerated(item), wanted)
        label = group(item) if group else None
        order, rows = schedule(case.name, i), []
        for j, sequence in enumerate(order):
            saved = replay["jobs"][i]["rows"][j]["retune"] if replay else None
            ns, release = [], {}
            for name in sequence:
                gc.collect(0)
                start = tick()
                if name == "Reference":
                    result = reference(item)
                elif name == "Live":
                    result = live.apply(item)
                else:
                    current = reload() if name == "Reload" else fit(saved)
                    result = current.apply(item)
                ns.append(tick()-start)
                check(result, wanted)
                if name in ("Reload", "Retune"):
                    if name == "Reload":
                        restored(current)
                        need(current.name_for(item) == live.name_for(item), "different restored route")
                    else:
                        log = receipt(current)
                    need(current.name_for(item) == dict(current.decisions)[label], "wrong route")
                    start = tick()
                    del current
                    release[name] = tick()-start
                del result
            rows.append(dict(ns=ns, release=release, retune=log))
        jobs.append(dict(order=order, rows=rows))
    return dict(prepare=prepare, fit=first, initial=receipt(live), profile=raw.decode("ascii"),
                capture=capture, probes=probes, jobs=jobs)
