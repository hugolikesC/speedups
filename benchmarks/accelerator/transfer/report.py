"""Build the specialist pattern index, using only the archived reviews."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
ACCESS = ("opaque", "declared", "formula")
KINDS = "table factor algebra representation grouping incremental dependency ranking batching pruning cache other".split()


def render():
    rows = json.loads((ROOT / "patterns.json").read_text(encoding="ascii"))
    apps = {p.parent.name for p in ROOT.parent.glob("[A-Z]*/workload.py")}
    if set(rows) != apps or len(rows) != 99:
        raise ValueError("the review roster differs from the public roster")
    primary, both, access = Counter(), Counter(), Counter()
    matrix = Counter()
    for code, row in rows.items():
        p, s, contract = row["primary"], row["secondary"], row["access"]
        if p not in KINDS or s not in KINDS + ["none"] or p == s or contract not in ACCESS:
            raise ValueError(f"invalid category in {code}")
        if set(row) != set("primary secondary access evidence reusable condition test".split()):
            raise ValueError(f"unexpected review schema in {code}")
        if not all(x and x.isascii() and x.isprintable() for x in row.values()):
            raise ValueError(f"invalid text in {code}")
        primary[p] += 1
        both[p] += 1
        if s != "none":
            both[s] += 1
        access[contract] += 1
        matrix[p, contract] += 1

    lines = [
        "# Which specialist techniques could a library reuse?",
        "",
        "Each of the [99 application teams](../README.md) reviewed its own specialist "
        "implementation after the [first comparison](../RESULTS.md). "
        "The teams identified one main way it saves work and optionally a second one. "
        "The [reviews](patterns.json) record the source evidence, proposed interface, "
        "conditions and a small test for each proposal. These are engineering judgments "
        "about this synthetic suite. They do not establish how much time any technique saved.",
        "",
        "## What the caller would need to supply",
        "",
        f"* **Opaque** means the existing callbacks, parameters and online stream may suffice "
        f"for the proposed idea ({access['opaque']} cases).",
        f"* **Declared** means the proposal would need an extra guarantee, such as a bounded "
        f"vocabulary or a known partition ({access['declared']} cases).",
        f"* **Formula** means the proposal relies on a particular representation, arithmetic "
        f"identity or restructuring of the calculation ({access['formula']} cases).",
        "",
        "The three middle columns classify the proposed transfer by the main mechanism "
        "of its specialist. The final column includes secondary mentions. "
        "One program may contribute to two rows of that column.",
        "",
        "| Mechanism | Main | Opaque | Declared | Formula | Either |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for kind in sorted(both, key=lambda k: (-primary[k], -both[k], k)):
        parts = (kind, primary[kind], *(matrix[kind, a] for a in ACCESS), both[kind])
        lines.append("| " + " | ".join(map(str, parts)) + " |")
    lines.extend([
        "",
        "## What to try first",
        "",
        f"Lookup tables lead in {primary['table']} applications. Of those, "
        f"{matrix['table', 'formula']} would need application knowledge for the proposed transfer. "
        "A simple table over a declared range is a narrower, testable feature. "
        "It can reuse all answers for that range if a function is total and the setup cost "
        "can be spread over many requests. A sparse stream over a huge range can favor "
        "evaluating keys on demand instead.",
        "",
        "For example, [cabinet assembly](../A/workload.py) factors costs before building "
        "a dense table. Simply enumerating the domain would still pay for thousands of "
        "independent calculations. [Garden displays](../I/workload.py) use a short byte "
        "table and a ranking threshold. An update that ties the final winner can still "
        "change the result if it promotes an earlier position.",
        "",
        "## Trace a proposal",
        "",
        "The identifier links to the source. Look up the same identifier in "
        "[patterns.json](patterns.json) for the exact proposal and test. "
        "Rebuild this index with `python3 -I -B -S report.py` and compare its output "
        "with this file. The category choices have no independent reviewer agreement score.",
        "",
        "| Application | Main | Other | Access |",
        "| --- | --- | --- | --- |",
    ])
    for code in sorted(rows, key=lambda c: (len(c), c)):
        row = rows[code]
        lines.append(f"| [{code}](../{code}/workload.py) | {row['primary']} | "
                     f"{row['secondary']} | {row['access']} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.stdout.write(render())
