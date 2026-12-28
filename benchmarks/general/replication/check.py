"""Synthetic algebra, record-shape and report checks. Does not open any real programs."""
import contextlib
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import sys
from types import SimpleNamespace as NS
from unittest import TestCase, main, mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report as r

SEEDS = (23, 59)
PIN = "a" * 64


def costs(panel, best=100_000, optimized=50_000):
    kinds = r.KINDS if panel < 2 else ("ordinary", "adverse")
    return {(tag, kind, seed): dict(direct=best, strong=best, rival=best, special=best,
                                     optimized=optimized)
            for tag in r.BUILDS for kind in kinds for seed in SEEDS}


def judged(panel, **kw):
    return r.judge(panel, "A", SEEDS, costs(panel, **kw))


def env(build):
    return dict(python="3." + build[1:] + ".1", os="Darwin", machine="arm64", hash_seed="280173")


def fresh_programs():
    programs = {}
    for tag in r.BUILDS:
        jobs = {}
        for (build, kind, seed), med in costs(2).items():
            if tag == build:
                med["competitor"] = med.pop("rival")
                jobs[f"A/{kind}/{seed}"] = dict(input=str(seed), input_bytes=10, output="z",
                                                  output_bytes=3, status=dict.fromkeys(med, "ok"),
                                                  ns={m: [1] + [v // 2] * 10 for m, v in med.items()})
        programs["A", tag] = dict(jobs=jobs, issues=[], labels=["x", "y"])
    return programs


def medians(job):
    return {m: sum(sorted(ns[1:])[4:6]) for m, ns in job["ns"].items()}


def fresh(programs):
    return r.fresh_entry(NS(medians=medians), SEEDS, "A",
                         dict(program=PIN, rival=PIN, application=PIN), programs)


class Gates(TestCase):
    def test_boundaries(self):
        for panel in range(3):
            self.assertFalse(judged(panel).failed)
            self.assertEqual(judged(panel, best=99_999, optimized=49_999).failed, ("D", "D"))
            self.assertEqual(judged(panel, optimized=50_001).failed, ("G", "G"))
            values = costs(panel)
            job = values["315", "adverse", 23]
            job["optimized"] = 200_000
            self.assertFalse(r.judge(panel, "A", SEEDS, values).failed)
            job["optimized"] += 1
            self.assertEqual(r.judge(panel, "A", SEEDS, values).failed, ("", "A"))

    def test_wins_and_product_are_distinct(self):
        v = costs(2)
        v["313", "ordinary", 23]["special"] = 50_000
        v["313", "ordinary", 59]["optimized"] = 12_500
        v["313", "ordinary", 59]["direct"] = 150_000
        v["313", "ordinary", 59]["strong"] = 150_000
        v["313", "ordinary", 59]["special"] = 150_000
        v["313", "ordinary", 59]["rival"] = 150_000
        self.assertEqual(r.judge(2, "A", SEEDS, v).failed, ("W", ""))

    def test_tiny_gap_and_rank(self):
        x = 10**15
        panels = [{code: r.Entry(None) for code in r.CODES} for _ in r.STAGES]
        for panel, rows in enumerate(panels):
            for code in ("A", "Z", "AA", "B"):
                med = costs(panel, 2*x, x)
                if code == "A" and not panel:
                    med["315", "second", 59]["direct"] -= 1
                    med["315", "third", 59]["optimized"] = 1
                if code == "B":
                    med["313", "adverse", 59]["optimized"] += 1
                rows[code] = r.Entry(r.judge(panel, code, SEEDS, med))
        self.assertEqual(r.ranking(panels), ["Z", "AA", "B", "A"])
        self.assertTrue(panels[0]["A"].passed)
        self.assertEqual(panels[0]["A"].score.weakest, (4 - Fraction(2, x), "315", "second"))
        self.assertEqual(list(r.attrition(panels))[-1], ("Fresh", 4, 4, 4, 0, 0, 4))

    def test_missing_or_malformed(self):
        for key in ("rival", "special", "optimized", "direct"):
            med = costs(2)
            del med["315", "adverse", 23][key]
            with self.assertRaises(ValueError):
                r.judge(2, "A", SEEDS, med)
        a = r.Audit()
        a.pin("X", "program", PIN)
        a.pin("X", "rival", "b" * 64)
        with self.assertRaises(ValueError):
            a.pin("X", "program", "c" * 64)
        with self.assertRaises(ValueError):
            a.remember(1, env("315"), "313")

    def test_added_control_can_break_only_adverse_gate(self):
        for panel, name in ((1, "rival"), (2, "special")):
            med = costs(panel)
            med["313", "adverse", 23][name] = 24_999
            score = r.judge(panel, "A", SEEDS, med)
            self.assertTrue(score.previous_pass)
            self.assertEqual(score.failed, ("A", ""))
            self.assertEqual(score.worst, Fraction(24_999, 50_000))

    def test_failed_fresh_controls_and_identity(self):
        programs = fresh_programs()
        self.assertTrue(fresh(programs).passed)
        programs["A", "315"]["issues"].append("identical-seeds-adverse")
        self.assertTrue(fresh(programs).passed)
        for method in ("competitor", "special", "direct", "optimized"):
            broken = deepcopy(programs)
            broken["A", "315"]["jobs"]["A/adverse/59"]["status"][method] = "mismatch." + PIN + "@0"
            item = fresh(broken)
            self.assertIsNone(item.score)
            self.assertIn(method + " mismatch@0", str(item.issues))
        programs["A", "315"]["jobs"]["A/ordinary/23"]["output"] = "wrong"
        self.assertIsNone(fresh(programs).score)

    def test_evaluator_adapters(self):
        # Simulate the three published verifier outputs with one complete code.
        files = [r.GENERAL / "outsiders" / f"py{b}.json" for b in r.BUILDS]
        records = {b: dict(status="verified", runtime=env(b), program_sources={"trial.py": PIN},
                           streams={f"A/{k}/{s}": dict(median2_ns=row)
                                    for (tag, k, s), row in costs(0).items() if tag == b})
                   for b in r.BUILDS}
        missing = dict(status="missing", records={b: {"status": "missing"} for b in r.BUILDS})
        entries = dict.fromkeys(r.CODES, missing)
        entries["A"] = dict(records=records, status="ranked", lead=True)
        screen = NS(build=lambda: dict(assignments=r.CODES, entries=entries, seeds=SEEDS),
                    root=lambda v, n=1: f"{float(v)**(1/n):.6f}")
        pins = {c: dict(program=PIN, rival=PIN) for c in r.CODES}
        problems = {c: "missing" for c in r.CODES[1:]}
        paired = {v: (dict(eligible=True), dict(eligible=True)) for v in ("3.13", "3.15")}
        summary = NS(twice=lambda job, m: job[m], group=lambda *a: (None, None, {"A": paired}, problems))

        def challenge_record(file, freeze, replay):
            self.assertTrue(replay)
            tag = file.stem[2:]
            cases = {f"A/{k}/{s}": m for (b, k, s), m in costs(1).items() if b == tag}
            return dict(code="A", runtime=env(tag), result=dict(cases=cases))

        d = NS(bind=lambda: None, locked=lambda: dict(record=dict(slots=pins)),
               screen=NS(LETTERS=r.CODES), HERE=r.GENERAL, t=NS(read=lambda p: p),
               verify=challenge_record, METHODS=("direct", "strong", "rival", "optimized"), FRESH=SEEDS)

        def verify(file, manifest, lock):
            tag = file.stem[2:]
            return dict(runtime=env(tag), batch="1/1", programs={"A": fresh_programs()["A", tag]})

        out = NS(medians=medians, t=NS(read=lambda p: p, verify=verify, HERE=r.GENERAL,
                                       LETTERS=r.CODES, inventory=lambda _: dict(pins=pins, seeds=SEEDS)))

        @contextlib.contextmanager
        def modules(folder, *names):
            yield {"": (screen,), "challenge": (d, summary), "outsiders": (out,)}[folder]

        with mock.patch.object(r, "modules", modules), mock.patch.object(Path, "exists", lambda p: p.parent.name == "A"):
            report = r.report(files).decode("utf-8")
            self.assertIn("**1 of 99** clear", report)
            self.assertIn("| 1 | A | **Pass**", report)
            self.assertIn("| — | CU | Incomplete", report)
            self.assertIn("| Author | 1 | 1 | 99 | 98 | 0 | 1 |", report)
            self.assertIn("](../outsiders/py315.json)", report)
            with self.assertRaises(ValueError):
                r.report(files + files)


if __name__ == "__main__":
    main()
