"""Fresh calendar histories for the four local validators in transfer and hybrid."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns, process_time_ns

import hybrid
import transfer

METHODS = {"direct": transfer.Plain, "lru": transfer.Entries,
           "rolling": transfer.Rolling, "hybrid": hybrid.Hybrid}
SEED = 369871
SAVES = 20
TOPICS = ("Screen printing", "Clay bowls", "Weaving", "Ink drawing", "Bookbinding",
          "Watercolour", "Photo walks", "Pattern cutting", "Paper marbling")


def session(week, index, sold=0):
    # Six daily time slots in each of six rooms, plus optional evening events.
    day, offset = divmod(index, 36)
    period, room = divmod(offset, 6)
    if index >= 252:
        day, period, room = index - 252, 7, 0
    return {"id": 40000 + 1000 * week + index, "title": TOPICS[(index + week) % len(TOPICS)],
            "slot": {"day": day + 1, "start": 540 + 90 * period, "minutes": 60},
            "room": transfer.ROOMS[room], "state": "open", "tags": ["studio", "beginner"],
            "ticket": {"open": True, "left": 40 + index % 20 - sold, "fee": 12.5}}


def damaged(rows, index, change):
    row = json.loads(rows[index])
    if change == "duplicate":
        bad = rows[index][:-1] + b',"\\u0069d":77}'
    elif change == "fraction":
        bad = rows[index].replace(b'"fee":12.5', b'"fee":250.000000000000001')
    else:
        row.update(change)
        bad = transfer.encode(row)
    return transfer.frame(rows[:index] + [bad] + rows[index + 1:])


def saves(counts, dense=False, mistakes=False):
    # Drafts precede the corresponding repaired save. The sale itself is valid.
    failures = {2: (0, {"room": "Cafe"}), 4: (15, {"tags": ["art"] * 7}),
                6: (16, {"slot": {"day": 0, "start": 610, "minutes": 30}}),
                8: (127, {"ticket": {"open": 1, "left": 40, "fee": 12.5}}),
                10: (128, {"note": "x" * 145}), 12: (251, "duplicate"),
                14: (250, "fraction"), 16: (251, {"state": "sold out"})}
    boards = [[transfer.encode(session(w, i)) for i in range(n)]
              for w, n in enumerate(counts)]
    for visit in range(SAVES):
        revision, week = divmod(visit, len(boards))
        rows = boards[week]
        if revision:
            for i in range(len(rows)) if dense else (93,):
                rows[i] = transfer.encode(session(week, i, revision))
        if mistakes and visit in failures:
            yield damaged(rows, *failures[visit]), False
        yield transfer.frame(rows), True


NOTE = ("请在开场前十五分钟到一层服务台领取参加证。场内提供纸张、铅笔和练习材料，无需自备工具。"
        "参加者可以选择中文讲解或手语翻译。活动结束后，请将公用材料放回原处，并从东侧出口离场。"
        "需要无障碍座位或安静休息区的观众，请提前联系服务台，工作人员会引导您入座。参观期间请勿使用闪光灯。")


def tours(escape):
    # A bilingual guide. Both exports decode to exactly the same events.
    rows = []
    for i in range(84):
        day, period = divmod(i, 12)
        row = {"id": 85000 + i, "title": "版画导览/Print tour",
               "slot": {"day": day + 1, "start": 1020 + 25 * period, "minutes": 20},
               "room": "Gallery", "state": "open", "tags": ["tour", "bilingual"],
               "ticket": {"open": True, "left": 40, "fee": 8.5}, "note": NOTE}
        raw = json.dumps(row, ensure_ascii=True, separators=(",", ":")).encode()
        if escape:
            raw = raw.replace(b"/", b"\\/")
        if len(raw) != 1024 + escape:
            raise AssertionError("unexpected tour body size")
        rows.append(raw)
    for visit in range(14):
        if visit:
            rows[0] = rows[0].replace(f'"left":{41-visit}'.encode(), f'"left":{40-visit}'.encode())
        shift = 12 * (visit % 7)
        yield transfer.frame(rows[shift:] + rows[:shift]), True


def highlights(pinned_first):
    # Same twelve documents, just exchange two four-week publishing passes.
    weeks = [[transfer.encode(session(w, i)) for i in range(257)] for w in range(4)]
    for view in ((1, 0, 2) if pinned_first else (0, 1, 2)):
        for week in weeks:
            if view == 0:
                rows = week[:256]
            else:
                rows = [week[254 + view]] + week[:255]
            yield transfer.frame(rows), True


def histories():
    yield "desk", list(saves((252,)))
    yield "repairs", list(saves((252,), mistakes=True))
    yield "dense", list(saves((252,), dense=True))
    yield "month-1008", list(saves((252,) * 4))
    yield "month-1024", list(saves((256,) * 4))
    yield "month-1025", list(saves((256, 256, 256, 257)))
    yield "roster-first", list(highlights(False))
    yield "pinned-first", list(highlights(True))
    yield "tour-1024", list(tours(False))
    yield "tour-1025", list(tours(True))


def require(ok, where):
    if not ok:
        raise AssertionError(where)


def verify_inputs(data):
    require([pair for pair in data["repairs"] if pair[1]] == data["desk"], "repairs")
    a, b = data["roster-first"], data["pinned-first"]
    require(b == a[4:8] + a[:4] + a[8:], "different weekly documents")
    for (left, _), (right, _) in zip(data["tour-1024"], data["tour-1025"], strict=True):
        require(left.replace(b"/", b"\\/") == right and json.loads(left) == json.loads(right),
                "tour exports differ in content")


def audit(name, examples):
    """Independent of timing. Check each save, including the rejected drafts."""
    stats = {}
    for method, build in METHODS.items():
        engine = build()
        counts, previous = [], 0
        for i, (doc, want) in enumerate(examples):
            saved = getattr(engine, "ref", None)
            require(engine.board(doc) is want, (name, method, i))
            if not want:
                require(getattr(engine, "ref", None) is saved, "rejected draft changed reference")
            if method == "direct":
                continue
            if method == "lru":
                total = engine.memo.cache_info().misses
            elif method == "hybrid":
                total = engine.memo.checked
            else:
                total = engine.checked
            counts.append(total - previous)
            previous = total
        if method == "direct":
            stats[method] = {"board_decodes": len(examples)}
        else:
            info = engine.info()
            require(info["retries"] == sum(not ok for _, ok in examples), "unexpected retry")
            info["event_decodes_per_save"] = counts
            stats[method] = info
    h = stats["hybrid"]
    require(h["lookups"] == h["checked"] + h["hits"], "hybrid lookup accounting")
    require(h["entries"] <= 1024 and h["memo_bytes"] <= 1024**2, "hybrid bounds")
    return stats


def verify_counts(case):
    """Check the cache effects independently of relative clock speeds."""
    stats, name = case["stats"], case["name"]
    if name.startswith(("month-", "roster-", "pinned-")):
        def passes(method):
            v = stats[method]["event_decodes_per_save"]
            return [sum(v[i:i+4]) for i in range(0, len(v), 4)]

        expected = {
            "month-1008": ([1008, 4, 4, 4, 4], [1008, 4, 4, 4, 4]),
            "month-1024": ([1024, 4, 4, 4, 4], [1024, 4, 1024, 4, 1024]),
            "month-1025": ([1025] * 5, [1025] * 5),
            "roster-first": ([1024, 0, 4], [1024, 0, 1024]),
            "pinned-first": ([1024, 0, 1024], [1024, 0, 4]),
        }
        require((passes("lru"), passes("hybrid")) == expected[name], name)
    elif name.startswith("tour-"):
        memo = stats["hybrid"]
        require(stats["lru"]["misses"] == 84 + 13, name)
        require((memo["hits"], memo["bypasses"]) ==
                ((83 * 13, 0) if name == "tour-1024" else (0, 84 * 14)), name)
    else:
        require(stats["rolling"]["checked"] == {"desk": 252 + 19, "dense": 252 * 20,
                                               "repairs": 252 + 19 + 8 + 5}[name], name)


def orders(number, rounds):
    """Each method takes every position and precedes each other method equally."""
    rng = Random(SEED + number)
    labels = list(METHODS)
    for _ in range(rounds // 4):
        rng.shuffle(labels)
        square = [[labels[(i + j) % 4] for j in (0, 1, 3, 2)] for i in range(4)]
        rng.shuffle(square)
        yield from square


def trial(method, examples):
    # No cached hashes, validation objects or answers survive between calls.
    fresh = [memoryview(doc).tobytes() for doc, _ in examples]
    w0, c0 = perf_counter_ns(), process_time_ns()
    engine = METHODS[method]()
    source = iter(fresh)
    out = [engine.board(next(source))]
    c1, w1 = process_time_ns(), perf_counter_ns()
    out.extend(map(engine.board, source))
    del engine
    c2, w2 = process_time_ns(), perf_counter_ns()
    for i, (answer, (_, expected)) in enumerate(zip(out, examples, strict=True)):
        require(answer is expected, (method, i))
    return dict(cold_cpu=c1-c0, cold_wall=w1-w0, all_cpu=c2-c0, all_wall=w2-w0)


def measure(name, examples, number, rounds):
    stats = audit(name, examples)
    docs, truth = zip(*examples)
    require(len(set(docs)) == len(docs), "whole calendar repeated")
    digest = sha256()
    for doc in docs:
        digest.update(len(doc).to_bytes(8, "big"))
        digest.update(doc)
    trials = []
    for order in orders(number, rounds):
        ns = {method: trial(method, examples) for method in order}
        trials.append(dict(order=order, ns=ns))
    return dict(name=name, bytes=sum(map(len, docs)), sha256=digest.hexdigest(),
                decisions=truth, stats=stats, trials=trials)


def summarize(case):
    verify_counts(case)
    trials = case["trials"]
    if not trials:
        return {}
    n = len(trials)
    order = [r["order"] for r in trials]
    for pos in range(4):
        require(Counter(row[pos] for row in order) == dict.fromkeys(METHODS, n // 4),
                "unbalanced method positions")
    pairs = Counter(pair for row in order for pair in zip(row, row[1:]))
    require(len(pairs) == 12 and set(pairs.values()) == {n // 4}, "unbalanced neighbors")
    return {m: {metric: median(t["ns"][m][metric] for t in trials)
                for metric in trials[0]["ns"][m]} for m in METHODS}


def run(rounds):
    data = dict(histories())
    verify_inputs(data)
    results = []
    for index, (name, examples) in enumerate(data.items()):
        case = measure(name, examples, index, rounds)
        case["median_ns"] = summarize(case)
        results.append(case)
    sources = {p.name: sha256(p.read_bytes()).hexdigest()
               for p in map(Path, (__file__, transfer.__file__, hybrid.__file__))}
    return dict(python=sys.version.split()[0], implementation=platform.python_implementation(),
                os=platform.system(), machine=platform.machine(), rounds=rounds, order_seed=SEED,
                source_sha256=sources, cases=results)


def table(record, metric):
    print(metric, "median ms | saves | invalid | direct | event LRU | rolling | hybrid")
    for case in record["cases"]:
        times = summarize(case)
        require(times == case["median_ns"], "saved medians disagree")
        truth = case["decisions"]
        print(" | ".join([case["name"], str(len(truth)), str(truth.count(False))]
                         + [f"{times[m][metric] / 1e6:.3f}" for m in METHODS]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify all decisions without timing")
    mode.add_argument("--json", action="store_true", help="emit all counters and raw timings")
    mode.add_argument("--report", type=Path, help="summarize a saved JSON run")
    parser.add_argument("--metric", default="all_cpu",
                        choices=("all_cpu", "all_wall", "cold_cpu", "cold_wall"))
    parser.add_argument("--rounds", type=int, default=8)
    args = parser.parse_args()
    if args.rounds < 4 or args.rounds % 4:
        parser.error("rounds must be a positive multiple of four")
    if args.report:
        table(json.loads(args.report.read_bytes()), args.metric)
    else:
        record = run(0 if args.check else args.rounds)
        if args.json:
            print(json.dumps(record, sort_keys=True, allow_nan=False))
        elif args.check:
            decisions = [v for case in record["cases"] for v in case["decisions"]]
            print("PASS", len(decisions), "decisions per method,", decisions.count(False),
                  "rejections,", len(record["cases"]), "histories")
        else:
            table(record, args.metric)
