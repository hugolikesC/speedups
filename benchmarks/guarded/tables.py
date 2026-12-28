"""Rebuild the Markdown report without opening applications or inspecting Git."""

import argparse
from math import exp, fsum, log
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial as t

CONTROLS = (*t.METHODS[:-1], "Best")


def medians(row, stage):
    ns = {method: [] for method in t.METHODS}
    for rnd in row[stage][1:]:
        for method, elapsed in rnd:
            ns[method].append(elapsed)
    answer = {}
    for name, values in ns.items():
        a = sorted(values)
        answer[name] = a[3]+a[4]
    answer["Best"] = min(answer[m] for m in t.METHODS[:-1])
    return answer


def summary(samples, builds):
    out = ["| Python | Control | Jobs | Wins / ties / losses | GM | Min–max | Control ms | Guarded ms | Sum ratio |",
           "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for env, rows in zip(builds, samples, strict=True):
        if not rows:
            continue
        y = [r["Guarded"] for r in rows]
        for method in CONTROLS:
            x = [r[method] for r in rows]
            ratios = [a/b for a, b in zip(x, y)]
            wins = sum(a > b for a, b in zip(x, y))
            ties = sum(a == b for a, b in zip(x, y))
            gm = exp(fsum(map(log, ratios))/len(rows))
            out.append(f"| {env} | {method} | {len(rows)} | {wins} / {ties} / {len(rows)-wins-ties} "
                       f"| {gm:.3f} | {min(ratios):.3f}–{max(ratios):.3f} "
                       f"| {sum(x)/2e6:.3f} | {sum(y)/2e6:.3f} | {sum(x)/sum(y):.3f} |")
    return out + [""]


def rowline(label, sample, meta):
    base = sample["Guarded"]
    lower = ", ".join(m for m in t.METHODS[:-1] if sample[m] < base) or "—"
    ratios = " | ".join(f"{sample[m]/base:.4f}" for m in CONTROLS)
    sizes = " / ".join(str(meta[k]) for k in ("units", "positions", "blocked", "matches"))
    return f"| {label} | {sizes} | {base/2e6:.6f} | {ratios} | {lower} |"


def detail():
    return ["| Job | Units / starts / blocked / matches | Guarded ms | Direct | Find | Screen | Best | Strictly faster controls |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]


def render(files):
    lock = t.lockfile()
    data = [t.read(path) for path in files]
    checked = [t.verify(body, lock) for body in data]
    builds = [d["runtime"]["python"] for d in data]
    t.need([v.split(".")[1] for v in builds] == ["13", "15"], "supply 3.13 then 3.15")
    batch = data[0]["batch"]
    t.need(batch in ("all", "history") and data[1]["batch"] == batch, "supply matching complete records")
    t.need(checked[0]["history"] == checked[1]["history"], "historical inputs or results differ")
    t.need(all(data[0]["runtime"][k] == data[1]["runtime"][k] for k in ("arch", "os")), "host identity")
    env = data[0]["runtime"]
    out = ["# Literal guard results", "",
           f"CPython {builds[0]} and {builds[1]} on {env['os']} {env['arch']}. "
           "Cold includes compilation after purging the regex cache. Compiled starts with a "
           "ready scanner. Both collect the complete match objects for each document.", "",
           "Each ratio divides a control median by the Guarded median. Above one favors "
           "Guarded. Best is the lowest of three control medians per job in hindsight. "
           "GM weights each job equally in log space. Sum ratio divides sums of medians. "
           "Wins and losses compare exact medians before rounding. Units are characters or bytes. "
           "Starts count all literal occurrences, including overlaps. Blocked counts starts "
           "preceded by the excluded literal, even when the suffix would fail.", "",
           "## Historical Markdown", "",
           "The three snapshots share one project. Raw links include every regex match "
           "before label filtering. Loading, parsing the Git fixture and validating captures "
           "are outside the clocks.", ""]
    for stage in t.STAGES:
        out.extend([f"### {stage.title()}", ""])
        panel, lines = [], []
        for version, body in zip(builds, data):
            rows = []
            for case in t.fixtures.HISTORY:
                item = body["history"][case]
                sample = medians(item, stage)
                rows.append(sample)
                lines.append(rowline(f"{case}, {version}", sample, item["meta"]))
            panel.append(rows)
        out += summary(panel, builds) + detail() + lines + [""]

    if batch == "all":
        usable, unavailable = [], []
        for code in t.jobs.CODES:
            a, b = (c["applications"][code] for c in checked)
            if "jobs" in a and a == b:
                usable.append(code)
            elif "jobs" in a and "jobs" in b:
                unavailable.append(f"- {code} has differing labels, inputs or answers.")
            else:
                def status(x):
                    if "missing" in x:
                        return "missing"
                    if "jobs" in x:
                        return "valid"
                    return x["rejected"] + " " + x["reason"]
                unavailable.append(f"- {code} had {status(a)} on {builds[0]} and {status(b)} on {builds[1]}.")
        seeds = data[0]["seeds"]
        out.extend(["## Independent applications", "",
                    f"{len(usable)} of {len(t.jobs.CODES)} slots have identical complete evidence "
                    f"on both builds. Seeds were {seeds[0]} and {seeds[1]}. Only those matched slots "
                    "enter the paired tables. Each application contributes two jobs per traffic type "
                    "and build. The two seeds share an implementation.", ""])
        if unavailable:
            out.extend(["### Unavailable for paired results", "", *unavailable, ""])
        breakdown = []
        for stage in t.STAGES:
            for kind in t.jobs.KINDS:
                title = f"{kind.title()}, {stage}"
                out.extend(["### " + title, ""])
                if not usable:
                    out.extend(["No complete pairs.", ""])
                    continue
                panel = [[], []]
                complete = dict.fromkeys(CONTROLS, 0)
                breakdown += ["### " + title, ""] + detail()
                for code in usable:
                    four = []
                    for j, body in enumerate(data):
                        app = body["applications"][code]
                        for i, seed in enumerate(seeds, 1):
                            row = app["jobs"][f"{seed}/{kind}"]
                            sample = medians(row, stage)
                            panel[j].append(sample)
                            four.append(sample)
                            name = f"{code} {app['label']} ({row['meta']['kind']}), {builds[j]}, seed {i}"
                            breakdown.append(rowline(name, sample, row["meta"]))
                    for method in CONTROLS:
                        complete[method] += all(r["Guarded"] < r[method] for r in four)
                breakdown.append("")
                out += summary(panel, builds)
                claims = ", ".join(f"{complete[m]} against {m}" for m in CONTROLS)
                out.extend([f"Of {len(usable)} matched applications, the counts where Guarded won "
                            f"on both seeds and both releases were {claims}.", ""])
        if breakdown:
            out.extend(["## Per-job comparisons", "",
                        "Seed 1 and seed 2 refer to the two recorded seeds in order.", "", *breakdown])
    out.extend(["See the [plan](PLAN.md) for the controls, exclusions and limits. The workload "
                "counts and timings describe these inputs. They do not establish a universal speedup.", "",
                "Source manifest " + data[0]["manifest"] + "."])
    return "\n".join(out)+"\n"


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("files", type=Path, nargs="*", default=[HERE/"py313.json", HERE/"py315.json"])
    cli.add_argument("--out", type=Path)
    args = cli.parse_args(argv)
    result = render(args.files)
    if args.out is None:
        sys.stdout.write(result)
    else:
        with args.out.open("x", encoding="utf-8", newline="\n") as f:
            f.write(result)


if __name__ == "__main__":
    main()
