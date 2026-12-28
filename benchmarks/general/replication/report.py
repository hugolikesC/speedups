"""Join the three verified general panels by code and source identity. No clocks."""
import argparse
from collections import Counter
from contextlib import contextmanager, redirect_stdout
from dataclasses import dataclass
from fractions import Fraction
from importlib import import_module
from math import prod
from pathlib import Path
import re
import sys


GENERAL = Path(__file__).resolve().parents[1]
CODES = tuple((chr(64 + (i-1)//26) if i > 26 else "") + chr(65 + (i-1)%26)
              for i in range(1, 100))
BUILDS = ("313", "315")
STAGES = ("Author", "Challenge", "Fresh")
KINDS = ("first", "second", "third", "adverse")
REFERENCES = ("direct", "strong", "rival", "special")
LINKS = ("programs", "challenge", "outsiders")


def require(test, message):
    if not test:
        raise ValueError(message)


def version(env):
    match = re.fullmatch(r"3\.(13|15)\.\d+", env["python"])
    require(match and env["os"] == "Darwin" and env["machine"] == "arm64"
            and str(env["hash_seed"]) == "280173", "unexpected platform")
    return "3" + match[1]


@contextmanager
def modules(folder, *names):
    """The public reporters have overlapping local module names."""
    before = sys.path[:]
    target = GENERAL / folder
    local = ("tables", "trial", "driver", "summary", "evaluate")
    stored = {key: sys.modules.pop(key) for key in local if key in sys.modules}
    try:
        sys.path.insert(0, str(target))
        yield tuple(import_module(key) for key in names)
    finally:
        sys.path[:] = before
        for key in local:
            sys.modules.pop(key, None)
        sys.modules.update(stored)


@dataclass(frozen=True)
class Job:
    code: str
    build: str
    kind: str
    seed: int
    control: str
    best2: int
    ratio: Fraction


@dataclass(frozen=True)
class Score:
    panel: int
    jobs: tuple
    products: tuple
    weakest: tuple
    failed: tuple
    previous_pass: bool | None

    @property
    def worst(self):
        return min(j.ratio for j in self.jobs if j.kind == "adverse")


@dataclass(frozen=True)
class Entry:
    score: Score | None
    issues: tuple = ()

    @property
    def passed(self):
        return self.score is not None and not self.score.failed


def judge(panel, code, seeds, medians, *, omit_last=False):
    """Index by (build, kind, seed). Require all controls for all matched calls."""
    kinds = KINDS if panel < 2 else ("ordinary", "adverse")
    names = REFERENCES[:panel + 2 - int(omit_last)]
    require(len(set(seeds)) == len(seeds) == 2, "two distinct seeds")
    require(set(medians) == {(b, k, s) for b in BUILDS for k in kinds for s in seeds},
            "incomplete matched matrix")
    jobs, families, products, failed = [], [], [], []
    for build in BUILDS:
        ordinary, adverse, refs = [], [], []
        for kind in kinds:
            pair = []
            for seed in seeds:
                row = medians[build, kind, seed]
                require(all(type(row.get(m)) is int and row[m] > 0 for m in (*names, "optimized")),
                        "incomplete or invalid method medians")
                name = min(names, key=row.get)
                ratio = Fraction(row[name], row["optimized"])
                jobs.append(Job(code, build, kind, seed, name, row[name], ratio))
                if kind == "adverse":
                    adverse.append(ratio)
                else:
                    pair.append(ratio)
                    refs.append(row[name])
            if pair:
                families.append((prod(pair), build, kind))
                ordinary.extend(pair)
        products.append(prod(ordinary))
        half = len(refs) // 2
        tests = dict(G=products[-1] >= 2**len(refs), W=min(ordinary) > 1,
                     A=min(adverse) >= Fraction(1, 2),
                     D=sum(sorted(refs)[half-1:half+1]) >= 200_000)
        failed.append("".join(key for key, ok in tests.items() if not ok))
    weakest = min(families, key=lambda x: x[0])
    previous = None
    if panel and not omit_last:
        # Same calls and inputs. Restrict the control set for a descriptive check.
        previous = not judge(panel, code, seeds, medians, omit_last=True).failed
        require(previous or any(failed), "adding a control cannot create a pass")
    return Score(panel, tuple(jobs), tuple(products), weakest,
                 tuple(failed) if any(failed) else (), previous)


def parse_key(code, key):
    owner, kind, seed = key.split("/")
    require(owner == code and str(int(seed)) == seed, "unexpected job")
    return kind, int(seed)


class Audit:
    def __init__(self):
        self.builds = {}
        self.pins = {}

    def remember(self, panel, env, tag=None):
        build = version(env)
        require(tag is None or tag == build, "file and runtime differ")
        require(self.builds.setdefault((panel, build), env["python"]) == env["python"],
                "mixed patch versions within a panel")
        return build

    def pin(self, code, role, digest):
        if digest is not None:
            require(re.fullmatch("[a-f0-9]{64}", digest) and
                    self.pins.setdefault((code, role), digest) == digest,
                    f"source mismatch for {code} {role}")

    def author(self, data):
        require(tuple(data["assignments"]) == CODES and set(data["entries"]) == set(CODES),
                "original roster")
        answer = {}
        for code in CODES:
            entry = data["entries"][code]
            times = {}
            for tag in BUILDS:
                record = entry["records"][tag]
                if record["status"] != "verified":
                    continue
                self.remember(0, record["runtime"], tag)
                self.pin(code, "program", record["program_sources"]["trial.py"])
                for key, job in record["streams"].items():
                    times[(tag, *parse_key(code, key))] = job["median2_ns"]
            if entry["status"] == "ranked":
                score = judge(0, code, data["seeds"], times)
                require(entry["lead"] == (not score.failed), "author gate disagreement")
                answer[code] = Entry(score)
            else:
                require(entry["status"] in ("missing", "failed"), f"invalid author record {code}")
                why = [tag + " missing" for tag in BUILDS if entry["records"][tag]["status"] == "missing"]
                if entry["status"] == "failed":
                    why.append("declared failure")
                answer[code] = Entry(None, tuple(why))
        return answer

    def challenge(self, d, summary):
        d.bind()
        freeze = d.locked()
        require(tuple(d.screen.LETTERS) == CODES, "challenge roster")
        index = {}
        for code in CODES:
            for role, pin in freeze["record"]["slots"][code].items():
                self.pin(code, role, pin)
            for tag in BUILDS:
                path = d.HERE / code / f"py{tag}.json"
                if not path.exists():
                    continue
                item = d.verify(d.t.read(path), freeze, replay=True)
                self.remember(1, item["runtime"], tag)
                require(item["code"] == code, "wrong challenger file")
                index[code, tag] = item
        _, _, scores, problems = summary.group(d, freeze, index.values())
        answer = {code: Entry(None, (problem,)) for code, problem in problems.items()}
        for code, rows in scores.items():
            times = {}
            for tag in BUILDS:
                for key, job in index[code, tag]["result"]["cases"].items():
                    times[(tag, *parse_key(code, key))] = {m: summary.twice(job, m) for m in d.METHODS}
            score = judge(1, code, d.FRESH, times)
            require(all(row[0]["eligible"] for row in rows.values()) == score.previous_pass,
                    "challenge base gate disagreement")
            require(all(row[1]["eligible"] for row in rows.values()) == (not score.failed),
                    "challenge gate disagreement")
            answer[code] = Entry(score)
        return answer

    def fresh(self, tables, files):
        t = tables.t
        manifest = t.read(t.HERE / "sources.json")
        lock = t.inventory(manifest)
        require(tuple(t.LETTERS) == CODES, "fresh roster")
        programs, splits = {}, {}
        for path in files:
            body = t.verify(t.read(path), manifest, lock=lock)
            tag = self.remember(2, body["runtime"])
            split = body["batch"].split("/")[1]
            require(splits.setdefault(tag, split) == split, "mixed partitions")
            for code, prog in body["programs"].items():
                require((code, tag) not in programs, "duplicate fresh recording")
                programs[code, tag] = prog
        answer = {}
        for code in CODES:
            pins = lock["pins"][code]
            for role in ("program", "rival"):
                self.pin(code, role, pins[role])
            answer[code] = fresh_entry(tables, lock["seeds"], code, pins, programs)
        return answer


def fresh_entry(tables, seeds, code, pins, programs):
    errors = ["missing " + name for name, pin in pins.items() if pin is None]
    notes, times, paired = [], {}, []
    for tag in BUILDS:
        item = programs.get((code, tag))
        if item is None:
            errors.append(tag + " missing")
            continue
        identity = {}
        for issue in item["issues"]:
            if issue in ("identical-seeds-ordinary", "identical-seeds-adverse"):
                notes.append(issue)
            else:
                errors.append(tag + " " + issue)
        for key, row in item["jobs"].items():
            kind, seed = parse_key(code, key)
            if "error" in row:
                errors.append(f"{tag} {kind}/{seed} " + row["error"])
                continue
            identity[key] = tuple(row[f] for f in ("input", "input_bytes", "output", "output_bytes"))
            bad = [(m, status) for m, status in row["status"].items() if status != "ok"]
            if bad:
                for method, why in bad:
                    if why.startswith("missing-") and why[8:] in pins and not pins[why[8:]]:
                        continue
                    why = re.sub(r"mismatch\.[a-f0-9]{64}", "mismatch", why)
                    errors.append(f"{tag} {kind}/{seed} {method} {why}")
                continue
            med = tables.medians(row)
            med["rival"] = med.pop("competitor")
            times[tag, kind, seed] = med
        paired.append((item["labels"], identity))
    if len(paired) == 2 and paired[0] != paired[1]:
        errors.append("inputs, outputs or labels differ across builds")
    score = None if errors else judge(2, code, seeds, times)
    return Entry(score, tuple(dict.fromkeys(errors + notes)))


def ranking(data):
    require(len(data) == 3 and all(set(stage) == set(CODES) for stage in data), "full roster")
    ranked = [code for code in CODES if all(stage[code].score for stage in data)]
    return sorted(ranked, reverse=True, key=lambda c: (
        min(stage[c].score.weakest[0] for stage in data),
        min(stage[c].score.worst for stage in data)))


def attrition(data):
    entering = list(CODES)
    for name, stage in zip(STAGES, data, strict=True):
        n = len(entering)
        complete = [c for c in entering if stage[c].score]
        entering = [c for c in complete if stage[c].passed]
        yield (name, sum(bool(r.score) for r in stage.values()),
               sum(r.passed for r in stage.values()), n,
               n - len(complete), len(complete) - len(entering), len(entering))


def location(job):
    return f"{job.code}/{job.kind}/{job.seed} · {job.build} {job.control}"


def table(header, rows):
    yield "| " + " | ".join(header) + " |"
    yield "| " + " | ".join(["---"] * len(header)) + " |"
    for row in rows:
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def render(data, builds, root, raw):
    ranked = ranking(data)
    winners = [c for c in ranked if all(stage[c].passed for stage in data)]
    strict = [c for c in winners if all(stage[c].score.worst > 1 for stage in data)]
    yield "# Which proposals hold up on another application?"
    yield ""
    yield (f"**{len(winners)} of 99** clear every gate on both builds in all three panels. "
           f"**{len(ranked)} of 99** have complete comparisons. "
           f"Of the {len(winners)} survivors, {len(strict)} also beat every control on every adverse job.")
    yield ""
    yield "All-stage survivors in consistency order " + (", ".join(winners) or "—") + "."
    yield ""
    yield "## Progression"
    yield ""
    yield ("Paired and pass count the whole panel independently. The final four columns follow "
           "just the candidates still in contention. Unscored includes missing sources, incomplete "
           "pairs and recorded failures.")
    yield ""
    yield from table(("Stage", "Paired /99", "Pass /99", "Enter", "Unscored", "Gate loss", "Remain"),
                     attrition(data))
    yield ("Each row compares Optimized with the fastest required control on each input. "
           "Author uses Direct and Strong. Challenge adds Rival on the same families with new seeds. "
           "Fresh adds Special on a different author's application. Every control must succeed, including on adverse inputs.")
    yield ""
    yield ("The [fixed rule](PLAN.md) requires an ordinary geometric mean of at least 2× (G), "
           "strict ordinary wins (W), each adverse ratio at least 0.5× (A), and a median ordinary "
           "control duration of at least 50 μs (D), on each build separately. "
           "Ratios divide the matched control median by the optimized median. "
           "Larger favors Optimized. All decisions use exact products and doubled medians.")
    yield ""
    yield "## Wins and counterexamples"
    yield ""
    yield ("Each row covers both builds and both seeds of that panel's paired codes. "
           "The shortest control column breaks tied labels in Direct, Strong, Rival, Special order. "
           "The last two columns identify a smallest matched ratio, including the winning control's name.")
    yield ""
    rows = []
    for i, panel in enumerate(data):
        eligible = [panel[c].score for c in CODES if panel[c].score]
        for adverse in (False, True):
            jobs = [j for s in eligible for j in s.jobs if (j.kind == "adverse") == adverse]
            counts = Counter(j.control for j in jobs)
            split = "/".join(str(counts[k]) if n < i+2 else "—" for n, k in enumerate(REFERENCES))
            wins = sum(j.ratio > 1 for j in jobs)
            ties = sum(j.ratio == 1 for j in jobs)
            low = min(jobs, key=lambda j: j.ratio, default=None)
            rows.append((STAGES[i], "Adverse" if adverse else "Ordinary", len(jobs),
                         f"{wins}/{ties}/{len(jobs)-wins-ties}", split,
                         root(low.ratio) if low else "—", location(low) if low else "—"))
    yield from table(("Stage", "Traffic", "Jobs", "W/T/L", "Shortest control D/S/R/Special",
                      "Min ×", "Job · build & control"), rows)
    yield ("How much does the added control matter on **the same jobs**? Recompute all four "
           "gates for the complete codes in each panel with its last control omitted. "
           "No calls or inputs change. Dropped counts only passes lost by adding this control.")
    yield ""
    rows = []
    for panel, name in ((1, "Rival"), (2, "Special")):
        entries = [e for e in data[panel].values() if e.score]
        before = sum(e.score.previous_pass for e in entries)
        after = sum(e.passed for e in entries)
        rows.append((STAGES[panel], name, len(entries), before, after, before-after))
    yield from table(("Stage", "Added", "Paired", "Without", "All", "Dropped"), rows)
    yield "## Consistency ranking and full register"
    yield ""
    yield ("The rank key is the weakest two-seed geometric mean across the 14 ordinary family, stage "
           "and build combinations. Ties use the worst adverse ratio and then assignment order. "
           "A high rank alone does not qualify. Each stage cell links to its source folder and shows "
           "the lower build's ordinary GM with missed gates for 313/315 (· means clear). "
           "The last column is the smallest adverse ratio across all stages. Unpaired codes follow unranked.")
    yield ""

    def row(rank, code):
        entries = [stage[code] for stage in data]
        cells = []
        for i, item in enumerate(entries):
            if item.score:
                flags = "/".join(x or "·" for x in item.score.failed) or "pass"
                text = root(min(item.score.products), 2 if i == 2 else 6) + " " + flags
            else:
                text = "unscored"
            cells.append(f"[{text}](../{LINKS[i]}/{code}/)")
        weak = worst = "—"
        if rank:
            scores = [e.score for e in entries]
            low = min(scores, key=lambda s: s.weakest[0])
            product, tag, kind = low.weakest
            weak = f"{root(product, 2)} {STAGES[low.panel]} {tag} {kind}"
            worst = root(min(s.worst for s in scores))
        decision = "**Pass**" if code in winners else ("Miss" if rank else "Incomplete")
        return rank or "—", code, decision, *cells, weak, worst

    rows = [row(i, code) for i, code in enumerate(ranked, 1)]
    rows.extend(row(None, code) for code in CODES if code not in ranked)
    yield from table(("#", "Code", "Decision", *STAGES, "Weakest ×", "Adverse ×"), rows)
    yield "## Exclusions and repeated inputs"
    yield ""
    issues = [(code, STAGES[i], " · ".join(item.issues))
              for code in CODES for i, panel in enumerate(data)
              if (item := panel[code]).issues]
    if issues:
        yield ("A repeated seed input retains both planned weights. Other entries explain why a "
               "comparison lacks a score. A control error blocks the comparison even if Optimized returned a valid result.")
        yield ""
        yield from table(("Code", "Stage", "Detail"), issues)
    else:
        yield "No exclusions or fresh-panel repeated-seed flags."
        yield ""
    yield "## Evidence and limits"
    yield ""
    yield ("The [author](../programs/) and [challenge](../challenge/) code folders contain the raw per-code records. "
           "Fresh recordings " + (", ".join(raw) or "—") + ".")
    yield ""
    yield "Recorded CPython builds on Darwin arm64, with hash seed 280173"
    yield ""
    yield from table(("Panel", "3.13", "3.15"), ((name, *(builds.get((i, tag), "—") for tag in BUILDS))
                                               for i, name in enumerate(STAGES)))
    yield ("All ratios are within-job comparisons. The stages reuse code, the first two share generators, "
           "and peer authors knew the interface. The 14 comparisons are related. No time ratio matches "
           "different applications. Verification checks the supplied records and replies. It cannot certify "
           "clock readings, rule out common mistakes or establish performance on arbitrary software.")


def report(paths):
    audit = Audit()
    with redirect_stdout(sys.stderr):
        with modules("", "tables") as (screen,):
            author = audit.author(screen.build())
            root = screen.root
        with modules("challenge", "driver", "summary") as (driver, summary):
            challenge = audit.challenge(driver, summary)
        with modules("outsiders", "tables") as (outsiders,):
            fresh = audit.fresh(outsiders, paths)
    links = []
    for path in paths:
        rel = path.resolve().relative_to((GENERAL / "outsiders").resolve()).as_posix()
        require(re.fullmatch("[A-Za-z0-9_./-]+", rel), "use simple filenames under outsiders")
        links.append(f"[{rel}](../outsiders/{rel})")
    lines = render((author, challenge, fresh), audit.builds, root, links)
    return ("\n".join(lines) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--batches", type=Path, nargs="+", help="fresh panel files under outsiders/")
    parser.add_argument("--check", type=Path, help="require exact agreement with a saved Markdown report")
    args = parser.parse_args()
    if not __debug__:
        parser.error("run with assertions enabled")
    paths = args.batches
    if paths is None:
        paths = [p for tag in BUILDS if (p := GENERAL / "outsiders" / f"py{tag}.json").exists()]
    data = report(paths)
    if args.check:
        require(args.check.read_bytes() == data, "report differs")
        print("Three-panel report matches")
    else:
        sys.stdout.buffer.write(data)


if __name__ == "__main__":
    main()
