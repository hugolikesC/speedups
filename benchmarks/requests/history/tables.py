"""Recompute evidence costs on the 24 original nested-query test streams."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import compare as study
from analyzer import analyze
from sequence_report import table
from compare import trials as t


def results():
    source = t.read(study.HERE / "test-313.json")
    t.check_header(study, source, "test")
    validator = t.module(study.HERE, "H/audit.py")
    rows = {}
    for key, sample in t.streams(study, "test"):
        answers = validator.validate_workload(sample)
        rec = source["cases"][key]["info"]
        t.need(study.signature(sample) == rec["input_sha256"] and
               t.digest(ascii(answers).encode("ascii")) == rec["output_sha256"], key)
        row = analyze(sample, expected=answers, max_refs=2_000_000)
        t.need(row["complete"] == 1 and row["direct_calls"] == rec["calls"]["Memo"], key)
        rows[key] = row
    return rows


def main():
    rows = results()
    print("# Reusing more than one prior path\n")
    print("The [analyzer](README.md) tracks three ways of answering the same questions. "
          "Direct shares work inside a single frame. Last checks one earlier path per "
          "question. History also checks older paths, sharing their common prefixes. "
          "They all produce the [original answers](../RESULTS.md). These are counts. "
          "They do not measure time or establish a lower bound.\n")
    fields = ("direct_calls", "last_calls", "history_calls", "history_extra_hits",
              "last_verify_reads", "last_verify_asks", "history_verify_reads", "history_verify_asks",
              "last_peak_refs", "history_refs", "history_unshared_refs")
    sums = {k: sum(r[k] for r in rows.values()) for k in fields}
    print("## Executions and checks\n")
    left = []
    for key, r in [*rows.items(), ("Total", sums)]:
        left.append([key, *(f"{r[k]:,}" for k in fields[:4]),
                     f'{r["last_verify_reads"] + r["last_verify_asks"]:,}',
                     f'{r["history_verify_reads"] + r["history_verify_asks"]:,}'])
    table(["Stream", "Direct", "Last", "History", "Extra hits", "Last probes", "History probes"], left)
    print("Probes count individual field reads and child checks during validation. A "
          "cheap calculation may cost less than its probes. A repeated encounter within "
          "one frame can use that frame's memo. Each full history stayed within the "
          "analyzer's two-million-reference and 64 MiB payload limits.\n")
    print("## Logical references\n")
    print("Last reports the largest count during each stream. History reports its "
          "final count with prefix sharing and the final count for separate traces. "
          "One reference means an observation or a terminal answer. Object sizes, "
          "tables and interning can change actual memory requirements.\n")
    table(["Stream", "Last peak", "History shared", "History separate"],
          [[k, *(f"{r[x]:,}" for x in fields[8:])] for k, r in rows.items()])


if __name__ == "__main__":
    main()
