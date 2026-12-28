"""Replay the general screen, rank every verified pair and publish the complete register."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial

need = trial.t.need
VERSIONS = ("313", "315")
BASES = ("direct", "strong", "faster")
ASSIGNMENTS = trial.LETTERS


def unique(pairs):
    d = dict(pairs)
    need(len(d) == len(pairs), "duplicate JSON key")
    return d


def load(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def root(value, n=1):
    """Six decimal places, half up. Find a scaled nth root using integer arithmetic."""
    x, y = value.numerator * 10**(6*n), value.denominator
    lo, hi = 0, 1 << ((x.bit_length() + n - 1) // n)
    while hi - lo > 1:
        k = (lo + hi) // 2
        if k**n * y <= x:
            lo = k
        else:
            hi = k
    if (2*lo + 1)**n * y <= x * 2**n:
        lo += 1
    return f"{lo//10**6}.{lo%10**6:06d}"


def aggregate(values):
    p = prod(values, start=Fraction(1))
    return dict(product=[str(p.numerator), str(p.denominator)], geo=root(p, len(values)),
                wins=sum(x > 1 for x in values), ties=sum(x == 1 for x in values),
                losses=sum(x < 1 for x in values))


def twice(row, name):
    ns = sorted(x[name] for x in row["ns"])
    return ns[2] + ns[3]


def score(record):
    code = record["sources"]["code"]
    streams, programs = {}, {}
    values = {b: [] for b in BASES}
    references, adverse = [], []
    for kind, label in zip(trial.KINDS, record["labels"], strict=True):
        pair = {b: [] for b in BASES}
        for seed in trial.SEEDS:
            key = f"{code}/{kind}/{seed}"
            row = record["cases"][key]
            med = {m: twice(row, m) for m in trial.METHODS}
            med["faster"] = min(med["direct"], med["strong"])
            rates = {b: Fraction(med[b], med["optimized"]) for b in BASES}
            streams[key] = dict(median2_ns=med, ratios={b: root(v) for b, v in rates.items()},
                                **{k: row[k] for k in ("input", "output", "input_literal_bytes",
                                                       "output_literal_bytes")})
            if kind == "adverse":
                adverse.append(rates["faster"])
            else:
                references.append(med["faster"])
                for b in BASES:
                    pair[b].append(rates[b])
                    values[b].append(rates[b])
        programs[kind] = dict(label=label)
        if kind != "adverse":
            programs[kind]["metrics"] = {b: aggregate(pair[b]) for b in BASES}

    need(len(references) == 6 and len(adverse) == 2, "screen dimensions")
    # Each reference is already twice a median. The next median divides by two again.
    center4 = sum(sorted(references)[2:4])
    faster = values["faster"]
    gates = dict(geo=prod(faster) >= 2**6, wins=all(x > 1 for x in faster),
                 adverse=2 * min(adverse) >= 1, duration=center4 >= 4 * 50_000)
    return dict(programs=programs, streams=streams,
                ordinary={b: aggregate(values[b]) for b in BASES},
                reference_median4_ns=center4, worst_adverse=root(min(adverse)), gates=gates,
                passes=all(gates.values()))


def one(code, version):
    file = f"programs/{code}/py{version}.json"
    entry = dict(file=file)
    path = trial.directory(code) / f"py{version}.json"
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return dict(entry, status="missing")
    except OSError:
        return dict(entry, status="invalid", error="unreadable")
    entry["file_sha256"] = sha256(raw).hexdigest()
    stage = "JSON"
    try:
        data = load(raw)
        stage = "record identity"
        original = data["record"]
        need(original["sources"]["code"] == code and type(original["format"]) is int, stage)
        stage = "replay or source check"
        record = trial.verify(data, "replay")
        env = record["runtime"]
        stage = "runtime"
        need(env["python"].startswith("3." + version[1:] + ".")
             and env["os"] == "Darwin" and env["machine"] == "arm64", stage)
    except Exception:
        # Never inject exceptions, source text or local paths into the public register.
        return dict(entry, status="invalid", error=stage)
    return dict(entry, status="verified", runtime=env, record_sha256=data["sha256"],
                program_sources=record["sources"]["program"], **score(record))


def identity(row):
    return (row["program_sources"], [p["label"] for p in row["programs"].values()],
            {k: (v["input"], v["output"], v["input_literal_bytes"], v["output_literal_bytes"])
             for k, v in row["streams"].items()})


def product(row):
    return Fraction(*map(int, row["ordinary"]["faster"]["product"]))


def build():
    need(len(ASSIGNMENTS) == len(set(ASSIGNMENTS)) == 99 and ASSIGNMENTS[-1] == "CU",
         "expected all 99 assignments")
    path = HERE / "failures.json"
    raw = path.read_bytes() if path.exists() else None
    failures = load(raw) if raw is not None else {}
    need(type(failures) is dict and set(failures) <= set(ASSIGNMENTS)
         and all(type(s) is str and s.isprintable() and s.strip() for s in failures.values()),
         "failures.json must map known codes to nonempty public single-line reasons")
    entries, exact = {}, {}
    for code in ASSIGNMENTS:
        rows = {v: one(code, v) for v in VERSIONS}
        item = entries[code] = dict(records=rows, reason=failures.get(code))
        states = {r["status"] for r in rows.values()}
        if "invalid" in states:
            item["status"] = "invalid"
        elif "missing" in states:
            item["status"] = "failed" if code in failures else "missing"
        elif identity(rows["313"]) != identity(rows["315"]):
            item.update(status="invalid", error="runtime inputs, outputs, labels or sources differ")
        else:
            need(code not in failures, f"{code} has a verified pair and a failure declaration")
            limiting = min(VERSIONS, key=lambda v: product(rows[v]))
            exact[code] = product(rows[limiting])
            item.update(status="ranked", limiting=limiting, score=root(exact[code], 6),
                        lead=all(v["passes"] for v in rows.values()))
    # Stable sort preserves the original A, B, ..., Z, AA, ... order for equal scores.
    ranking = sorted(exact, key=exact.get, reverse=True)
    for i, code in enumerate(ranking, 1):
        entries[code]["rank"] = i
    leads = [code for code in ranking if entries[code]["lead"]]
    counts = Counter(x["status"] for x in entries.values())
    return dict(schema="general-screen-v1", assignments=list(ASSIGNMENTS), denominator=99,
                seeds=list(trial.SEEDS), sources={**trial.sources(),
                "tables.py": sha256(Path(__file__).read_bytes()).hexdigest()},
                failures_sha256=sha256(raw).hexdigest() if raw is not None else None,
                counts={k: counts[k] for k in ("ranked", "missing", "invalid", "failed")},
                ranking=ranking, leads=leads, entries=entries)


def literal(text):
    return "".join(c if c.isalnum() or c in " .,-" else f"&#{ord(c)};" for c in text)


def us(median2):
    return f"{median2//2000}.{5*(median2%2000):04d}"


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|---|" + "---:|" * (len(head)-1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def render(data):
    counts, entries = data["counts"], data["entries"]
    leads = data["leads"]
    print("# General optimization screen\n")
    print(f"**{len(leads)}/99 major leads** from {counts['ranked']}/99 verified pairs. "
          f"Registered failures {counts['failed']}, other missing pairs {counts['missing']}, "
          f"invalid pairs {counts['invalid']}. Unranked assignments remain in the denominator.\n")
    print("Qualifying codes in rank order are " + (", ".join(leads) if leads else "none") + ".\n")
    print("These [author-designed tests](PLAN.md) use three ordinary programs and one adverse "
          "program with two seeds each. A lead still needs independent baselines and new applications. "
          "Complete replay checks the answers and inputs. It cannot authenticate the clock readings.\n")
    print("## Paired ranking\n")
    print("D, S and F divide the median times for Direct, Strong and their faster median on each "
          "stream by Optimized. Above one favors Optimized. GM gives the geometric mean across "
          "six ordinary streams. Rank uses the smaller F GM of the two runtimes. Exact ties "
          "follow assignment order. The CPython links contain raw nanoseconds and run orders.\n")
    print("Each runtime must pass four tests. **geo** requires F GM ≥ 2. **wins** requires F > 1 "
          "on all six. **adverse** requires both adverse F ratios ≥ 0.5. **duration** requires "
          "a median ordinary faster reference of at least 50 µs. Decisions use exact values "
          "before rounding. Adverse columns follow seeds " + " and ".join(map(str, data["seeds"])) + ".\n")
    ranked = []
    for code in data["ranking"]:
        item = entries[code]
        for record in item["records"].values():
            ref = record["reference_median4_ns"]
            adverse = [record["streams"][f"{code}/adverse/{s}"]["ratios"]["faster"] for s in data["seeds"]]
            ranked.append([item["rank"], code, "yes" if item["lead"] else "no", item["score"],
                           f"[{record['runtime']['python']}]({record['file']})",
                           *(record["ordinary"][b]["geo"] for b in BASES),
                           record["ordinary"]["faster"]["wins"], *adverse,
                           f"{ref//4000}.{25*(ref%4000):05d}",
                           ", ".join(k for k, v in record["gates"].items() if not v) or "—"])
    table(["Rank", "Code", "Lead", "Score", "CPython", "D GM", "S GM", "F GM", "F wins",
           "Adverse 1", "Adverse 2", "F ref µs", "Missed"], ranked)

    print("## Unranked assignments\n")
    other = []
    for code in data["assignments"]:
        item = entries[code]
        if item["status"] == "ranked":
            continue
        summary = [r["status"] + (" — " + r["error"] if "error" in r else "")
                   for r in item["records"].values()]
        reason = " ".join(filter(None, (item["reason"], item.get("error"))))
        other.append([code, item["status"], *summary, literal(reason) if reason else "—"])
    if other:
        table(["Code", "Status", "3.13", "3.15", "Reason"], other)
    else:
        print("Every assignment supplied a verified pair.\n")

    for code in leads:
        print(f"## Lead {code}\n")
        print(f"[Application notes](programs/{code}/README.md). D, S and O times are "
              "six-pass medians in microseconds. Each ratio uses the same row.\n")
        details = []
        for record in entries[code]["records"].values():
            for kind, program in record["programs"].items():
                for seed in data["seeds"]:
                    stream = record["streams"][f"{code}/{kind}/{seed}"]
                    details.append([record["runtime"]["python"], kind, literal(program["label"]), seed,
                                    *(us(stream["median2_ns"][m]) for m in trial.METHODS),
                                    *(stream["ratios"][b] for b in BASES)])
        table(["CPython", "Program", "Application", "Seed", "D µs", "S µs", "O µs",
               "D/O", "S/O", "F/O"], details)


def encode(data):
    return (json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    action = p.add_mutually_exclusive_group()
    action.add_argument("--json", type=Path, help="also write a new machine-readable register")
    action.add_argument("--check", type=Path, help="compare an existing register with fresh replay")
    args = p.parse_args()
    if not __debug__ or (args.json and args.json.exists()):
        p.error("enable checks and choose a fresh --json path")
    data = build()
    if args.check:
        need(args.check.read_bytes() == encode(data), "register does not match replay")
        print("Register matches replay for all 99 assignments.")
    else:
        if args.json:
            with args.json.open("xb") as f:
                f.write(encode(data))
        render(data)
    if data["counts"]["invalid"]:
        raise SystemExit("Invalid records excluded. Inspect the unranked assignments.")


if __name__ == "__main__":
    main()
