"""Verify the repository from a source checkout with no network access."""
from __future__ import annotations

import argparse
from functools import partial
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


def documents():
    """Check published summaries and links without fetching remote pages."""
    catalog = json.loads((ROOT / "labs/catalog.json").read_bytes())
    reports = ROOT / "reports"
    index = (reports / "README.md").read_text(encoding="utf-8")
    summaries = [p for p in reports.glob("*.md") if p.name != "README.md"]
    summaries.extend(ROOT / "labs" / name / "SUMMARY.md" for name in catalog)
    summaries.extend((ROOT / "labs").glob("*/TRANSFER_SUMMARY.md"))
    summaries.extend((ROOT / "benchmarks").rglob("SUMMARY.md"))
    summaries.append(ROOT / "benchmarks/map-limits/REPORT.md")
    summaries.append(ROOT / "benchmarks/queries/SENSITIVITY.md")
    for p in summaries:
        count = len(p.read_text(encoding="utf-8"))
        if count != 4000:
            raise ValueError(f"Unexpected report length at {p.relative_to(ROOT)}: {count}")
        link = os.path.relpath(p, reports).replace(os.sep, "/")
        if f"]({link})" not in index:
            raise ValueError(f"Missing index entry for {link}")
    spec = spec_from_file_location("pathindex", ROOT / "speedups/pathindex.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    targets = module.PathIndex(ROOT)
    spec = spec_from_file_location("guarded", ROOT / "speedups/guarded.py")
    guarded = module_from_spec(spec)
    spec.loader.exec_module(guarded)
    pattern = guarded.compile_guarded("](", "!", r"([^#()\s]*)(?:#[^)]*)?\)")
    links = 0
    for folder in ("reports", "docs", "labs", "benchmarks", "examples", "tools", "galaxy", "speedups", ""):
        source = ROOT / folder
        pages = source.rglob("*.md") if folder else source.glob("*.md")
        for page in pages:
            if any(piece.startswith(".") for piece in page.relative_to(ROOT).parts):
                continue
            text = page.read_text(encoding="utf-8")
            for link in pattern.findall(text):
                if not link or ":" in link:
                    continue
                if not targets.contains(page.parent, unquote(link)):
                    raise ValueError(f"Broken link from {page.relative_to(ROOT)} to {link}")
                links += 1
    print(f"Checked {len(summaries)} short reports and {links} local links", flush=True)


def run(*args, root=ROOT):
    print("+ python -B", *args, flush=True)
    env = os.environ.copy()
    env.pop("PYTHONOPTIMIZE", None)
    env.pop("PYTHONPATH", None)
    subprocess.run([sys.executable, "-B", *args], cwd=root, env=env, check=True)


def generated_report(study, script, file, *args, root=ROOT):
    """Check the published tables from raw trials with no new measurements."""
    stored = (root / study / file).read_text(encoding="utf-8")
    env = os.environ.copy()
    env.pop("PYTHONOPTIMIZE", None)
    env.pop("PYTHONPATH", None)
    env["PYTHONIOENCODING"] = "utf-8"
    computed = subprocess.check_output(
        [sys.executable, "-B", study + "/" + script, *args], cwd=root,
        text=True, encoding="utf-8", env=env)
    if computed.rstrip() != stored.rstrip():
        raise ValueError(f"Tables in {study}/{file} differ from the audited data")


def archived(args, run, generated_report):
    """Keep the old source checks intact without modifying the checkout."""
    batches = "benchmarks/batched-cache"
    run(batches + "/check.py")
    for part in ("A", "O", "P", "Q", "S", "H"):
        run(f"{batches}/{part}/check.py")
    run(batches + "/lifetime/check.py")
    generated_report(batches + "/cycle", "report.py", "RESULTS.md")
    generated_report(batches + "/cycle", "width.py", "WIDTH.md")
    for part in ("B", "C", "D", "E", "F", "R", "G", "I", "J", "K", "L", "M", "greedy"):
        run(f"{batches}/{part}/check.py")
    run(batches + "/N/check.py", "--synthetic")
    run(batches + "/report.py", "--check")
    run(batches + "/measure.py", "--verify", batches + "/apps-16-315-131047.json", "--replay")
    run(batches + "/package/compare.py", "--check")
    generated_report(batches, "report.py", "RESULTS.md")
    generated_report(batches, "certify.py", "BOUNDS.md")
    generated_report(batches + "/package", "report.py", "RESULTS.md")
    native_cache = batches + "/native"
    run(native_cache + "/transfer/check.py")
    run(native_cache + "/audit_native.py", *(["--replay"] if args.native else []))
    generated_report(native_cache, "report.py", "RESULTS.md")
    run(native_cache + "/sensitivity/check.py")
    generated_report(native_cache + "/sensitivity", "sensitivity.py", "RESULTS.md")
    if args.native:
        run(native_cache + "/runner.py", "--screen", "--check-roster")
        run("-I", native_cache + "/install/check.py")
        run("-bb", "-X", "dev", native_cache + "/tax/check.py")
    confirmed = native_cache + "/confirmation"
    for part in "ABCDEFGHIJKLMNOPQRS":
        run(f"{confirmed}/{part}/check.py")
    run(confirmed + "/drive.py", "--check")
    run(confirmed + "/check.py")
    generated_report(confirmed, "report.py", "RESULTS.md")
    generated_report(confirmed, "memory.py", "MEMORY.md")
    if args.native:
        run(confirmed + "/drive.py", "--replay")
    stress = native_cache + "/stress"
    run(stress + "/trial.py", "--check")
    run(stress + "/report.py", "--check")
    generated_report(stress, "report.py", "RESULTS.md")
    if args.native:
        run("-bb", "-X", "dev", native_cache + "/trim/check.py")
        run(stress + "/trial.py", "--replay")
    run("benchmarks/changes/check.py")
    run("benchmarks/changes/Q/check.py")
    run("benchmarks/changes/check_dashboard.py")
    generated_report("benchmarks/changes", "report.py", "RESULTS.md")
    run("benchmarks/changes/trie/check.py")
    run("benchmarks/changes/package/check_package.py")
    generated_report("benchmarks/changes/package", "report.py", "RESULTS.md")
    run("-bb", "-m", "unittest", "discover", "-s", "tests", "-p", "test_validated.py")
    run("benchmarks/changes/validated/compare.py", "--check")
    run("benchmarks/changes/validated/compare.py", "--verify",
        "benchmarks/changes/validated/retest-315-451719.json")
    generated_report("benchmarks/changes/validated", "report.py", "RESULTS.md")
    run("benchmarks/changes/retest/P/check_repair.py")
    run("benchmarks/changes/retest/Q/check.py")
    run("benchmarks/changes/retest/H/check.py")
    run("benchmarks/changes/retest/budget/budget.py", "--check")
    retest = "benchmarks/changes/retest"
    run(retest + "/lookahead/check.py")
    run(retest + "/lookahead/counts.py", "--check")
    run(retest + "/window/check.py")
    run(retest + "/window/check_pairs.py")
    run(retest + "/weighted/check.py", "--quick")
    generated_report(retest + "/weighted", "charges.py", "CHARGES.md")
    run(retest + "/clocks/compare.py", "--check")
    generated_report(retest + "/clocks", "report.py", "RESULTS.md")
    run("benchmarks/changes/retest/report.py", "--check")
    generated_report("benchmarks/changes/retest", "report.py", "RESULTS.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labs", action="store_true", help="include standalone lab checks")
    parser.add_argument("--bench", action="store_true", help="also run lab benchmarks and challenges")
    parser.add_argument("--native", action="store_true", help="include native-only labs")
    args = parser.parse_args()
    if args.native and not (args.labs or args.bench):
        parser.error("use --native with --labs or --bench")
    if sys.version_info < (3, 10):
        parser.error("Python 3.10 or newer required")
    documents()
    run("-m", "unittest", "discover", "-s", "tests")
    if os.name == "posix":
        run("-m", "unittest", "tools.streamlines.test_streamlines")
    run("-I", "-S", "-bb", "benchmarks/accelerator/check.py")
    run("-I", "-S", "tools/check_accelerator.py")
    run("-I", "-S", "-bb", "tools/check_order.py")
    run("-I", "-S", "-bb", "tools/check_columns.py")
    run("-m", "examples.accelerator")
    run("benchmarks/flight-transfer/check.py")
    run("benchmarks/interval-transfer/check.py")
    run("benchmarks/queries/check.py", "--quick")
    restart = "labs/history/restart"
    run(restart + "/once/check.py")
    run(restart + "/store/check.py")
    if shutil.which("git"):
        run(restart + "/check.py")
    else:
        print("Git unavailable, skipping the temporary repository fixture", flush=True)
    run(restart + "/report.py", "--check")
    generated_report(restart, "report.py", "RESULTS.md")
    run(restart + "/transfer/tables.py", "--check")
    generated_report(restart + "/transfer", "tables.py", "RESULTS.md")
    live = "labs/history/live"
    run(live + "/trees/check.py")
    if shutil.which("git"):
        for file in ("pipe/check.py", "counts/check.py", "check.py"):
            run(live + "/" + file)
    run(live + "/tables.py", "--check")
    generated_report(live, "tables.py", "RESULTS.md")
    next_live = live + "/next"
    run(next_live + "/rows/check.py")
    if shutil.which("git"):
        for check in ("stream", "edge", "space", "chunks"):
            run(next_live + "/" + check + "/check.py")
        run(next_live + "/check.py")
        if os.name == "posix":
            run(next_live + "/delta/check.py")
            run(next_live + "/limits/check.py")
    for folder in (next_live, next_live + "/limits"):
        run(folder + "/tables.py", "--check")
        generated_report(folder, "tables.py", "RESULTS.md")
    scan = next_live + "/scan"
    generated_report(scan, "tables.py", "RESULTS.md")
    pair = scan + "/pair/package"
    generated_report(pair, "trial.py", "RESULTS.md", "--report",
                     pair + "/py313.json", pair + "/py315.json")
    run(scan + "/pair/check.py")
    if args.native:
        for part in ("", "/controls", "/pair"):
            run(scan + part + "/check.py", "--build")
        if shutil.which("git") and os.name == "posix":
            run(scan + "/engine/check.py")
            run(scan + "/lazy/check.py")
    churn = live + "/churn"
    if shutil.which("git"):
        run(churn + "/fixtures/check.py")
        run(churn + "/expected/check.py")
    run(churn + "/tables.py", "--check")
    generated_report(churn, "tables.py", "RESULTS.md")
    run("labs/validation/transfer.py", "--check")
    run("labs/validation/hybrid.py", "--check")
    run("labs/validation/next.py", "--check")
    run("benchmarks/filter-order/review/check_audit.py")
    run("benchmarks/filter-order/matched/check.py")
    generated_report("benchmarks/filter-order/matched", "report.py", "RESULTS.md")
    generated_report("benchmarks/filter-order", "report.py", "RESULTS.md")
    for probe in ("check.py", "check_review.py"):
        run("benchmarks/map-guard/" + probe, *(["--native"] if args.native else []))
    run("benchmarks/weighted-search/check.py")
    run("labs/ranked_search/weighted/check_scans.py", "--quick")
    run("labs/ranked_search/weighted/check_fast.py", "--quick")
    run("labs/ranked_search/weighted/check_planners.py")
    run("labs/ranked_search/weighted/check_planning_times.py")
    weighted = "labs/ranked_search/weighted"
    run(weighted + "/uncertain/check.py", "--quick")
    run(weighted + "/scenarios/check.py", "--quick")
    generated_report("benchmarks/weighted-search/uncertain", "archive.py", "RESULTS.md")
    run(weighted + "/check_integer_lottery.py", "--quick")
    for suffix in ("315", "310", "313"):
        generated_report(weighted, "bench_integer_lottery.py", f"INTEGER-{suffix}.md",
                         "--verify", f"{weighted}/integer-{suffix}.json")
    run("labs/ranked_search/weighted/frontier/oracle.py")
    run("labs/ranked_search/weighted/multicap/check.py", "--quick")
    generated_report("benchmarks/weighted-search/multiple", "policies.py", "RESULTS.md")
    generated_report("benchmarks/weighted-search/time", "report.py", "RESULTS.md",
                     "benchmarks/weighted-search/time/result.json")
    run("labs/ranked_search/weighted/check_guarded.py", "--quick")
    generated_report("benchmarks/weighted-search", "guarded_report.py", "GUARDED.md")
    generated_report("benchmarks/weighted-search", "report.py", "RESULTS.md")
    run("benchmarks/race/verify.py")
    run("benchmarks/race/check_timed.py", "--quick")
    study = "benchmarks/independent-races"
    run(study + "/check.py")
    generated_report(study, "report.py", "RESULTS.md", study + "/run-1.json",
                     study + "/run-2.json")
    run("benchmarks/sampling/check.py")
    run("benchmarks/sampling/review/fees.py")
    run("benchmarks/sampling/review/pairs.py")
    run("benchmarks/check_balance.py")
    from historical import snapshot
    with snapshot() as folder:
        archived(args, partial(run, root=folder), partial(generated_report, root=folder))
    run("benchmarks/confirmation/check_cached.py")
    run("benchmarks/confirmation/Q/check.py")
    run("benchmarks/confirmation/verification/I/check.py")
    run("benchmarks/confirmation/verification/check_adapter.py")
    run("benchmarks/confirmation/verification/check_results.py")
    generated_report("benchmarks/confirmation", "report.py", "RESULTS.md")
    run("benchmarks/confirmation/validation/check.py")
    records = "benchmarks/record-output"
    graph = "benchmarks/graph-edits"
    pipeline = "benchmarks/pipeline"
    requests = "benchmarks/requests"
    for folder in (records, graph, requests):
        run("-bb", folder + "/compare.py", "--audit")
        generated_report(folder, "tables.py", "RESULTS.md")
    run("-bb", requests + "/verification/review.py")
    for letter in "ABCDEF":
        run("-bb", requests + "/verification/review.py", requests + "/" + letter + "/candidate.py")
    run("-I", "-S", "-bb", requests + "/project/check.py")
    run("-m", "examples.rows.try_rows")
    run("-m", "examples.queries.try_queries")
    imports = "benchmarks/imports"
    generated_report(imports, "trial.py", "RESULTS.md", "--report",
                     imports + "/py313.json", imports + "/py315.json")
    run("-bb", requests + "/transfer/check.py")
    run("-bb", requests + "/history/check.py")
    generated_report(requests + "/history", "tables.py", "RESULTS.md")
    generated_report(requests + "/transfer", "tables.py", "RESULTS.md")
    engines = requests + "/native"
    run("-I", "-S", "-bb", engines + "/audit/check.py", "--reference")
    generated_report(engines, "tables.py", "RESULTS.md")
    generated_report(engines + "/memory", "tables.py", "RESULTS.md")
    generated_report(engines + "/startup", "tables.py", "RESULTS.md")
    generated_report(engines + "/startup/load", "tables.py", "RESULTS.md")
    objects = "benchmarks/objects"
    for part in ("C", "D", "F", "G", "H", "project"):
        run("-bb", objects + "/" + part + "/check.py")
    generated_report(objects, "tables.py", "RESULTS.md")
    generated_report(objects + "/repeat", "tables.py", "RESULTS.md")
    strings = objects + "/next"
    wide = engines + "/wide"
    for folder in (wide, strings, strings + "/repeat"):
        generated_report(folder, "tables.py", "RESULTS.md")
    for area in ("documents", "sealed", "scale"):
        run("-I", "-S", "-bb", f"{strings}/{area}/check.py")
    for folder in (wide + "/memory", wide + "/resident", strings + "/space"):
        for v in ("313", "315"):
            generated_report(folder, "driver.py", f"PY{v}.md", "--report", f"{folder}/py{v}.json")
    run("-I", "-S", "-bb", engines + "/review/check.py")
    run(records + "/verification/check.py")
    run("-bb", records + "/edits/trial.py", "--audit")
    generated_report(records + "/edits", "tables.py", "RESULTS.md")
    generated_report(records + "/transfer", "tables.py", "RESULTS.md")
    order = records + "/verification"
    generated_report(order, "trial.py", "RESULTS.txt", "--report",
                     order + "/py313.json", order + "/py315.json")
    run("-bb", graph + "/builder/check.py")
    run("-bb", graph + "/verification/check.py")
    run("-bb", graph + "/package/check.py")
    if shutil.which("git"):
        run(graph + "/catalog/check.py")
    generated_report(graph + "/catalog", "tables.py", "RESULTS.md")
    run(pipeline + "/writers.py")
    for sub in ("A", "H", "verification", "package"):
        run("-bb", pipeline + "/" + sub + "/check.py")
    generated_report(pipeline, "tables.py", "RESULTS.md", "--replay")
    generated_report(pipeline + "/package", "tables.py", "RESULTS.md")
    run("-I", "-S", pipeline + "/package/real/check.py")
    fast = pipeline + "/accelerated"
    run("-I", "-S", fast + "/template/check.py")
    run(fast + "/H/check.py")
    run("-I", "-S", "-bb", fast + "/audit/check.py", "--reference")
    generated_report(fast, "tables.py", "RESULTS.md")
    generated_report(fast, "tables.py", "TRANSFER.md", "--transfer")
    generated_report(fast + "/next", "tables.py", "RESULTS.md")
    generated_report(fast + "/next/transfer", "tables.py", "RESULTS.md")
    generated_report(fast + "/libraries", "tables.py", "RESULTS.md")
    startup = fast + "/startup"
    generated_report(startup, "trial.py", "RESULTS.md", "--report",
                     startup + "/py313.json", startup + "/py315.json")
    generated_report(startup, "package.py", "PACKAGE.md", "--report")
    if (args.native and sys.implementation.name == "cpython"
            and sys.platform in ("darwin", "linux")
            and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1")):
        run(fast + "/native/check.py")
        run("-I", "-S", "-bb", objects + "/trial.py", "--audit")
        run("-I", "-S", "-bb", objects + "/edges/package.py")
        run("-I", "-S", "-bb", strings + "/writers.py")
        run("-I", "-S", "-bb", wide + "/native.py")
        run("-I", "-S", "-bb", wide + "/confirm.py", "--replay",
            *(f"{wide}/{stage}-{v}.json" for stage in ("development", "test", "project", "sealed")
              for v in ("313", "315")))
        run("-I", "-S", "-bb", engines + "/review/check.py", "--native")
        run("-I", "-S", "-bb", engines + "/trial.py", "--audit")
        run("-I", "-S", "-bb", engines + "/trial.py", "--replay",
            engines + "/py313.json", engines + "/py315.json")
        current = fast + "/next"
        run("-I", "-S", "-bb", current + "/portable/check.py")
        run("-I", "-S", "-bb", current + "/transfer/driver.py", "--replay",
            *(f"{current}/transfer/{g}-{v}.json" for g in ("apps", "views") for v in ("313", "315")))
        run("-I", "-S", "-bb", current + "/select_rows.py", "--audit")
        run("-I", "-S", current + "/select_rows.py", "--replay",
            *(current + "/" + f for f in ("development.json", "test-313.json", "test-315.json")))
        run("-I", "-S", "-bb", fast + "/compare.py", "--audit")
        run("-I", "-S", fast + "/compare.py", "--replay",
            *(f"{fast}/{group}-{v}.json" for group in ("test", "views", "apps") for v in ("313", "315")))
    run("benchmarks/universal/check.py")
    run("benchmarks/universal/S/check.py")
    generated_report("benchmarks/universal", "evidence.py", "RESULTS.md")
    h = "benchmarks/holdout2"
    for extra in ([], ["--rerun", h + "/replay.json"]):
        run(h + "/audit.py", "--source", h + "/frozen/speedups/adaptive.py", *extra)
    if args.labs or args.bench:
        for action in (("check", "bench", "challenge") if args.bench else ("check",)):
            run("tools/labs.py", action, *([] if args.native else ["--portable"]))
    print("All selected checks passed")


if __name__ == "__main__":
    main()
