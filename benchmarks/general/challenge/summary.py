"""Exact classification and a Markdown report for the independent challenge."""

from fractions import Fraction
from math import prod


VERSIONS = ("3.13", "3.15")


def twice(row, method):
    v = sorted(sample[method] for sample in row["ns"])
    return v[3] + v[4]


def score(d, code, result, names):
    ordinary, adverse = [], []
    individual = {m: [] for m in names}
    baseline = []
    rival_fastest = 0
    for key in d.keys(code):
        row = result["cases"][key]
        references = {m: twice(row, m) for m in names}
        fastest = min(references.values())
        optim = twice(row, "optimized")
        ratio = Fraction(fastest, optim)
        if key.split("/")[1] == "adverse":
            adverse.append(ratio)
        else:
            ordinary.append(ratio)
            baseline.append(fastest)
            for method, ns in references.items():
                individual[method].append(Fraction(ns, optim))
            if "rival" in names and references["rival"] < min(references["direct"],
                                                              references["strong"]):
                rival_fastest += 1
    d.t.need(len(ordinary) == 6 and len(adverse) == 2, "job split")
    # Times above are twice nanoseconds. Average the central pair for six jobs.
    central4 = sum(sorted(baseline)[2:4])
    ratio6 = prod(ordinary)
    eligible = (ratio6 >= 64 and min(ordinary) > 1 and min(adverse) >= Fraction(1, 2)
                and central4 >= 200_000)
    return dict(product=ratio6, ordinary=ordinary, adverse=adverse,
                median4=central4, eligible=eligible, rival_fastest=rival_fastest,
                individual={m: prod(values) for m, values in individual.items()})


def _gm(number):
    return f"{float(number) ** (1 / 6):.3f}"


def _ratio(number):
    return f"{float(number):.3f}"


def _split(values):
    wins, ties = sum(x > 1 for x in values), sum(x == 1 for x in values)
    return f"{wins}/{ties}/{len(values)-wins-ties}"


def _describe(result, d):
    return ", ".join(f"{key} {p['method']} {p['where']} pass {p['turn']} {p['reason']}"
                     for key, p in d.issues(result).items())


def group(d, freeze, items):
    observed, host, builds = {}, None, {}
    for item in items:
        code, env = item["code"], item["runtime"]
        version = env["python"].rsplit(".", 1)[0]
        d.t.need(version in VERSIONS, "expected 3.13 or 3.15")
        machine = (env["os"], env["machine"])
        d.t.need(host in (None, machine), "platform disagreement")
        host = machine
        d.t.need(builds.setdefault(version, env["python"]) == env["python"], "mixed builds")
        d.t.need((code, version) not in observed, "duplicate record " + code + "/" + version)
        observed[code, version] = item["result"]

    problems, scores = {}, {}
    slots = freeze["record"]["slots"]
    for code in d.screen.LETTERS:
        missing = [k for k, v in slots[code].items() if v is None]
        issues = []
        if missing:
            issues.append("Missing " + " and ".join(missing) + " at freeze")
        else:
            for version in VERSIONS:
                if (code, version) not in observed:
                    issues.append(f"{version} recording missing")
                else:
                    diagnostic = _describe(observed[code, version], d)
                    if diagnostic:
                        issues.append(f"{version} {diagnostic}")
        if not issues:
            a, b = (d.without_clocks(observed[code, v]) for v in VERSIONS)
            if d.t.wire(a) != d.t.wire(b):
                issues.append("Labels, inputs or outputs differ between interpreters")
        if issues:
            problems[code] = " / ".join(issues)
        else:
            scores[code] = {
                v: (score(d, code, observed[code, v], ("direct", "strong")),
                    score(d, code, observed[code, v], ("direct", "strong", "rival")))
                for v in VERSIONS}
    return host, builds, scores, problems


def render(d, freeze, items):
    host, builds, scores, problems = group(d, freeze, items)
    ranked = sorted(scores, key=lambda c: (-min(pair[1]["product"]
                                              for pair in scores[c].values()), c))
    prior = [c for c in ranked if all(pair[0]["eligible"] for pair in scores[c].values())]
    kept = [c for c in ranked if all(pair[1]["eligible"] for pair in scores[c].values())]
    dropped = [c for c in prior if c not in kept]
    paired = sum(d.available(freeze, c) for c in d.screen.LETTERS)
    lines = [
        "# Independent challenge on fresh inputs", "",
        f"{paired} of 99 slots were paired at freeze. {len(ranked)} have complete matching "
        f"results on both interpreters. The register below accounts for the other {len(problems)}.",
        "",
        f"Freeze `{freeze['sha256']}`.",
        "",
    ]
    if host:
        versions = " and ".join(builds[v] for v in VERSIONS if v in builds)
        lines += [f"Recorded on {host[0]} {host[1]} with CPython {versions}.", ""]
    lines += [
        "Three applications each have two new inputs. Selection still reflects the original "
        "authors’ applications. Each paired target has an independently written rival. "
        "The same proposal must clear the gates on both interpreters.",
        "",
        "The following counts apply the same gates to the same new inputs.",
        "",
        f"* Direct and Strong ({len(prior)})",
        f"* All three references ({len(kept)}) " + ", ".join(kept),
        f"* Lost qualification ({len(dropped)}) " + ", ".join(dropped),
        "",
        "Ratios divide the fastest reference median by Optimized on each matched input. "
        "Above one favors Optimized. Each GM gives equal weight to the six ordinary ratios. "
        "The gates require GM ≥ 2, six strict wins, both adverse ratios ≥ 0.5 and a median "
        "ordinary reference of at least 50 µs. Decisions use exact products before rounding. "
        "The smaller GM across versions sets the rank.",
        "",
        "| Target | Lower GM | 3.13 GM | 3.15 GM | Lowest adverse | Clears both |",
        "|---|---:|---:|---:|---:|:---:|",
    ]
    for c in ranked:
        pairs = scores[c]
        ratios = [pairs[v][1]["product"] for v in VERSIONS]
        worst = min(x for pair in pairs.values() for x in pair[1]["adverse"])
        lines.append(f"| [{c}]({c}/competitor.py) | {_gm(min(ratios))} | {_gm(ratios[0])} | "
                     f"{_gm(ratios[1])} | {_ratio(worst)} | {'yes' if c in kept else 'no'} |")
    for version in VERSIONS:
        lines += ["", f"## CPython {version}", "",
                  "D, S and R are separate ordinary GMs for Direct, Strong and Rival. "
                  "D+S and All choose the fastest per input. W/T/L and minimum use All. "
                  "Ref is the median of the six fastest reference times. "
                  "R first counts strict wins over both earlier references among the six. "
                  "The two adverse columns use All.", "",
                  f"| Target | D | S | R | D+S | All | W/T/L | Min | Ref µs | R first | "
                  f"Adverse {d.FRESH[0]} | Adverse {d.FRESH[1]} |",
                  "|---|" + "---:|" * 11]
        for c in ranked:
            base, all_ = scores[c][version]
            individuals = " | ".join(_gm(all_["individual"][k]) for k in d.METHODS[:3])
            adverse = " | ".join(_ratio(v) for v in all_["adverse"])
            lines.append(f"| {c} | {individuals} | {_gm(base['product'])} | {_gm(all_['product'])} | "
                         f"{_split(all_['ordinary'])} | {_ratio(min(all_['ordinary']))} | "
                         f"{all_['median4']/4000:.2f} | {all_['rival_fastest']} | {adverse} |")
    lines += ["", "## Incomplete or invalid comparisons", ""]
    if problems:
        lines += ["| Target | Evidence |", "|---|---|"]
        lines.extend(f"| {code} | {problem} |" for code, problem in problems.items())
    else:
        lines.append("Every target has a complete comparison.")
    lines += ["", "Pass 0 is warmup. A failed or missing trial disqualifies the entire target. "
              "Very short calls are noisy. The ranking is exploratory and provides no statistical "
              "or general performance guarantee. See [the plan](PLAN.md) for the cost boundary."]
    return "\n".join(line.rstrip() for line in lines) + "\n"
