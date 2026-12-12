"""Three text queries on a fixed public source tree. No checkout or import."""
from __future__ import annotations

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from random import Random
import re
import subprocess
import tarfile


REVISION = "7dcd5d357cf0e5ba598617a386a899664e44ed0a"
ROOT = Path(__file__).resolve().parents[2]
DEFINITION = re.compile(r"^ *(?:async +)?def +[A-Za-z_]+\(")
MEASUREMENT = re.compile(r"\b\d+(?:\.\d+)?\s*(?:[µμmun]?s|seconds?|milliseconds?|microseconds?)\b")
SYMBOL = re.compile(r"\b[A-Za-z_]\w*\b")


def records():
    data = subprocess.check_output(["git", "--no-replace-objects", "archive",
                                    "--format=tar", REVISION, "labs/"], cwd=ROOT)
    h = sha256()
    lines = []
    with tarfile.open(mode="r:", fileobj=BytesIO(data)) as t:
        for info in t:
            if not info.isfile() or not info.name.endswith((".md", ".py")):
                continue
            raw = t.extractfile(info).read()
            h.update(info.name.encode("utf-8") + b"\x00" + sha256(raw).digest())
            for n, line in enumerate(raw.decode("utf-8").splitlines(), 1):
                if line.strip():
                    lines.append((info.name, n, line))
    if h.hexdigest() != "c5cf76333ee242d91b99067c274247d21b57cc22989c0164f40d20cc25de8695":
        raise ValueError("unexpected input digest")
    return lines, h.hexdigest()


def cases(seed):
    """Operate on text as text. These queries do not attempt to parse Python."""
    lines, _ = records()
    rng = Random(seed)
    py = [r for r in lines if r[0].endswith(".py")]
    words = [r for r in lines if r[0].endswith(".md")]
    rng.shuffle(py)
    rng.shuffle(words)
    rng.shuffle(lines)
    # Select source lines with an annotated function return and a long signature.
    yield "s-signatures", (lambda r: bool(DEFINITION.match(r[2])),
                           lambda r: "->" in r[2],
                           lambda r: len(r[2]) >= 60), py
    # Select Markdown table rows quoting times in the standalone summaries.
    yield "s-timings", (lambda r: r[0].endswith("SUMMARY.md"),
                        lambda r: "|" in r[2],
                        lambda r: bool(MEASUREMENT.search(r[2]))), words
    # Find long, word-heavy non-comment lines in source and documentation.
    yield "s-wordy", (lambda r: len(r[2]) >= 60,
                      lambda r: len(SYMBOL.findall(r[2])) >= 6,
                      lambda r: not r[2].lstrip().startswith("#")), lines


if __name__ == "__main__":
    rows, signature = records()
    print(len(rows), "nonempty lines", signature)
    for name, predicates, rows in cases(431203):
        hits = sum(all(p(row) for p in predicates) for row in rows)
        print(name, len(rows), hits)
