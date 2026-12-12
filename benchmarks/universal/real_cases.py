"""Real Python source operations for a pure, ordered batch comparison.

Call cases(seed) from the repository root, or set SPEEDUPS_CORPUS_ROOT to
that checkout. The pinned public commit must exist locally. The only source
read is a Git archive of labs/*.py in that commit, including subdirectories.
The code being studied is read as data and never executed.

A seed selects 192 consecutive nonempty files in archive order. The import
and manifest passes use that entire span. The two higher-volume passes take
contiguous windows, in original source order. No request is resampled,
copied into another position, sorted by key or shuffled. Repeated entries
are actual occurrences in the source. The spans for different seeds can
overlap, and these related Python projects are not an industry-wide sample.

Outside timing, cases() reads and tokenizes the corpus, locates statement
boundaries and constructs the source windows. Each zero-argument make_items()
then decodes fresh UTF-8 strings or copies file bytes into a new list. It
does not hash, group or compare the new keys. The timed functions model
downstream work on data already extracted by an editor or source scanner.
Their timings exclude ingestion, tokenization and input materialization.
Tokenizer and AST details can vary by Python version. Use one interpreter
and seed for all methods in a comparison.
"""

from __future__ import annotations

import ast
from functools import partial
import hashlib
import html
import io
import keyword
from operator import itemgetter
import os
from random import Random
import re
import subprocess
import tarfile
import tokenize


REVISION = "e28835cc2b0d0aa1d36b77d0e83bac28f60967a6"
_SPAN = 192
_BOUNDARIES = re.compile(
    r"_+|(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])"
    r"|(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])"
)


def _source_files():
    archive = subprocess.check_output(
        ["git", "-C", os.environ.get("SPEEDUPS_CORPUS_ROOT", "."),
         "archive", "--format=tar", REVISION, "--", "labs/*.py"]
    )
    files = []
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tree:
        for member in tree:
            if (member.isfile() and member.size and member.name.startswith("labs/")
                    and member.name.endswith(".py")):
                with tree.extractfile(member) as stream:
                    files.append(stream.read())
    return files


def _window(rows, size, rng):
    if len(rows) < size:
        raise ValueError("Insufficient source rows in the pinned snapshot")
    start = rng.randrange(len(rows) - size + 1)
    return rows[start:start + size]


def _collect(blob, file_number, lines, identifiers, statements):
    encoding, _ = tokenize.detect_encoding(io.BytesIO(blob).readline)
    text = blob.decode(encoding)
    positions = [0]
    for line in io.StringIO(text):
        positions.append(positions[-1] + len(line))
        if len(line) >= 2 and line.strip():
            lines.append(line.encode("utf-8"))

    # Slice the real text. A logical statement may span several physical lines.
    first = True
    begin = None
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        kind, word = token.type, token.string
        if kind in (tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT):
            continue
        row, column = token.start
        if kind in (tokenize.NEWLINE, tokenize.ENDMARKER) or (
                kind == tokenize.OP and word == ";"):
            if begin is not None:
                end = positions[row - 1] + column
                statements.append(text[begin:end].encode("utf-8"))
            first, begin = True, None
            continue
        if kind == tokenize.NAME:
            if first and word in ("from", "import"):
                begin = positions[row - 1] + column
            if len(word) >= 2 and word not in keyword.kwlist:
                identifiers.append((word.encode("utf-8"), file_number, row, column))
        first = False


def _fresh_text(rows):
    return [row.decode("utf-8") for row in rows]


def _fresh_names(rows):
    return [[name.decode("utf-8"), number, line, column]
            for name, number, line, column in rows]


def _fresh_files(rows):
    return [memoryview(row).tobytes() for row in rows]


def _manifest(blob):
    """Content digest, byte length and newline count for an archive manifest."""
    return hashlib.sha256(blob).digest(), len(blob), blob.count(b"\n")


def _source_html(line):
    """Render one nonblank physical line as text inside an HTML pre element."""
    return html.escape(line.expandtabs(4), quote=False)


def _terms(record):
    """Index identifier words. The caller keeps the location beside the result."""
    return tuple(part.casefold() for part in _BOUNDARIES.split(record[0]) if part)


def _imports(statement):
    """Extract module, optional imported symbol and syntactic binding per alias."""
    node = ast.parse(statement).body[0]
    if isinstance(node, ast.Import):
        return tuple((item.name, None, item.asname or item.name.partition(".")[0])
                     for item in node.names)
    if isinstance(node, ast.ImportFrom):
        module = "." * node.level + (node.module or "")
        return tuple((module, item.name, item.asname or item.name) for item in node.names)
    raise ValueError("Expected an import statement")


def cases(seed):
    """Yield (name, pure function, fresh batch factory, optional projected key)."""
    rng = Random(seed)
    files = _window(_source_files(), _SPAN, rng)
    lines, identifiers, statements = [], [], []
    for number, blob in enumerate(files):
        _collect(blob, number, lines, identifiers, statements)
    lines = _window(lines, 8192, rng)
    identifiers = _window(identifiers, 4096, rng)
    yield "source_manifest", _manifest, partial(_fresh_files, files), None
    yield "source_html", _source_html, partial(_fresh_text, lines), None
    yield "source_terms", _terms, partial(_fresh_names, identifiers), itemgetter(0)
    yield "source_imports", _imports, partial(_fresh_text, statements), None
