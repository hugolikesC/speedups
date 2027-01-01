"""Offline Markdown report with exact pairwise medians and all slower jobs."""

import argparse
from math import exp, fsum, log
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial as t

a, b, need = t.a, t.b, t.need


def reason(row):
    if "missing" in row:
        return "missing"
    if "rejected" in row:
        return row["rejected"] + " " + row["reason"]
    return "available"


def identity(row):
    return row["label"], {key: tuple(job["meta"][k] for k in
           ("pattern", "inputs", "first_input", "answers")) for key, job in row["jobs"].items()}


def stats(pairs):
    ratios = [x/y for x, y in pairs]
    gm = exp(fsum(map(log, ratios)) / len(pairs))
    direct, auto = map(sum, zip(*pairs))
    wins = sum(x > y for x, y in pairs)
    ties = sum(x == y for x, y in pairs)
    return (f"{len(pairs)} | {wins} / {ties} / {len(pairs)-wins-ties} | {gm:.3f} "
            f"| {min(ratios):.3f}–{max(ratios):.3f} | {direct/2e6:.3f} | {auto/2e6:.3f} "
            f"| {direct/auto:.3f}")


def render(files, lock, legacy=False):
    records = [b.read(file) for file in files]
    checked = [t.verify(r, lock, legacy=legacy) for r in records]
    versions = [r["runtime"]["python"] for r in records]
    need([v.split(".")[1] for v in versions] == ["13", "15"], "use 3.13 then 3.15")
    env = records[0]["runtime"]
    need(all(env[k] == records[1]["runtime"][k] for k in ("machine", "os")), "different host types")
    seeds = records[0]["seeds"]
    stages = b.STAGES[1:] if legacy else b.STAGES
    families = ("All",) if legacy else ("All", *a.FAMILIES)
    paired, exclusions, notes = [], [], []
    for code in a.CODES:
        left, right = (c[code] for c in checked)
        if "jobs" not in left or "jobs" not in right:
            exclusions.append(f"- {code} had {reason(left)} on {versions[0]} and {reason(right)} on {versions[1]}.")
        elif identity(left) != identity(right):
            exclusions.append(f"- {code} differed in label, pattern, inputs or answers across releases.")
        else:
            paired.append(code)
            m = next(iter(left["jobs"].values()))["meta"]
            expected = "bytes" if a.CODES.index(code) % 2 else "str"
            if not legacy and (m["shape"], m["kind"]) != (a.family(code), expected):
                notes.append(f"- {code} was assigned {a.family(code)} {expected} and supplied {m['shape']} {m['kind']}.")
    title = ("Earlier guarded-marker applications" if legacy else "Automatic regex prefix promotion")
    out = [f"# {title}", "",
           f"{len(paired)} of 99 applications have complete paired evidence on CPython "
           f"{versions[0]} and {versions[1]} on {env['os']} {env['machine']}. "
           f"Seed 1 is {seeds[0]} and seed 2 is {seeds[1]}.", ""]
    if legacy:
        out += ["These are previously studied applications. The comparison includes only the "
                "ordinary and automatic compilers, each given the original raw regex. "
                "This separate analysis has no weight in the fresh experiment.", ""]
    else:
        out += ["The primary comparison uses ordinary series jobs across all matched slots. "
                "Once includes compiling and searching the first document only.", ""]
    out += ["Series includes compilation, the automatic decision where applicable and every "
            "document in order. Ready starts with the prepared pattern. Ready differences "
            "on unchanged sources measure variation between equivalent native scans. "
            "A separate sensitivity check sets those ratios to one.", "",
            "Direct median divided by Auto median exceeds one when Auto wins. GM weights jobs "
            "equally in log space. Sum ratio divides the two sums of medians. Strict outcomes "
            "use unrounded medians. Each application contributes two seeds per build and traffic type.", ""]
    if exclusions:
        out += ["## Outside the paired comparison", "", *exclusions, ""]
    if notes:
        out += ["## Assignment differences retained", "", *notes, ""]
    if not paired:
        return "\n".join(out) + "\n"

    def matches(code, family):
        return family == "All" or a.family(code) == family

    def samples(index, codes, kind):
        for code in codes:
            app = records[index]["rows"][code]
            for seed in seeds:
                yield app["jobs"][f"{seed}/{kind}"]

    out += ["## Actual decisions", "",
            "| Family | Paired apps | Rewritten on " + versions[0] + " | Rewritten on " + versions[1] + " |",
            "| --- | ---: | ---: | ---: |"]
    for family in families:
        codes = [c for c in paired if matches(c, family)]
        counts = [sum(next(iter(r["rows"][c]["jobs"].values()))["meta"]["changed"]
                      for c in codes) for r in records]
        out.append(f"| {family} | {len(codes)} | {counts[0]} | {counts[1]} |")
    for kind in a.KINDS:
        out += ["", "## " + kind.title(), "",
                "| CPython | Stage | Family | Jobs | Wins / ties / losses | GM | Min–max | Direct ms | Auto ms | Sum ratio |",
                "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for stage in stages:
            for j, version in enumerate(versions):
                for family in families:
                    codes = [c for c in paired if matches(c, family)]
                    rows = [b.medians(row, stage) for row in samples(j, codes, kind)]
                    if rows:
                        out.append(f"| {version} | {stage} | {family} | {stats(rows)} |")
        out.extend(["", "For prepared scans, treating unchanged sources as exact ties gives "
                    "the following geometric means across all paired jobs.", ""])
        for index, version in enumerate(versions):
            log_ratios = []
            for job in samples(index, paired, kind):
                x, y = b.medians(job, "ready")
                log_ratios.append(log(x/y) if job["meta"]["changed"] else 0.0)
            out.append(f"- CPython {version} gives {exp(fsum(log_ratios)/len(log_ratios)):.4f}×.")
    out += ["", "## Agreement across both seeds and builds", "",
            "Four ordinary wins means a strict win in all four ordinary comparisons. "
            "The final column also requires every adverse ratio to reach 0.5.", "",
            "| Stage | Family | Paired | Four ordinary wins | Also within twice Direct on adverse |",
            "| --- | --- | ---: | ---: | ---: |"]
    for stage in stages:
        for family in families:
            codes = [c for c in paired if matches(c, family)]
            wins = safe = 0
            for code in codes:
                def values(kind):
                    return [b.medians(row, stage) for i in range(2) for row in samples(i, [code], kind)]
                if all(x > y for x, y in values("ordinary")):
                    wins += 1
                    safe += all(2*x >= y for x, y in values("adverse"))
            out.append(f"| {stage} | {family} | {len(codes)} | {wins} | {safe} |")

    out += ["", "## Individual comparisons", "",
            "Each stage shows Direct ms / Auto ms / ratio. Y marks a source rewrite. "
            "Units count characters or bytes. Counts show the first document and full stream.", ""]
    header = " | ".join(stages)
    out += [f"| Application | CPython | Traffic | Seed | Y/N | Units | Matches | {header} | Slower Auto |",
            "| --- | --- | --- | ---: | --- | ---: | ---: | " + "---: | " * len(stages) + "--- |"]
    for code in paired:
        for i, version in enumerate(versions):
            app = records[i]["rows"][code]
            for kind in a.KINDS:
                for k, row in enumerate(samples(i, [code], kind), 1):
                    m = row["meta"]
                    values = {stage: b.medians(row, stage) for stage in stages}
                    cells = " | ".join(f"{x/2e6:.5f} / {y/2e6:.5f} / {x/y:.3f}" for x, y in values.values())
                    slower = ", ".join(s for s, (x, y) in values.items() if x < y) or "—"
                    name = f"{code} {app['label']} ({m['kind']})"
                    out.append(f"| {name} | {version} | {kind} | {k} | {'Y' if m['changed'] else 'N'} "
                               f"| {m['first_units']} / {m['units']} | {m['first_matches']} / {m['matches']} "
                               f"| {cells} | {slower} |")
    out += ["", "These applications share a protocol and seeds. Results cover this workload mix and "
            "host only. Source manifest " + b.digest(lock) + "."]
    return "\n".join(out)+"\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="*", default=[HERE/"py313.json", HERE/"py315.json"])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = render(args.files, t.lockfile())
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(report)
    else:
        sys.stdout.write(report)
