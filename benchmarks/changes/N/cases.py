"""Two read-only editor views over the pinned public speedups history."""

from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import posixpath
import re
import subprocess

TIP = "7dcd5d357cf0e5ba598617a386a899664e44ed0a"
CHAIN = "f7ea583941959df25c0b2cf43249d77cee57b4476812c2401278de690eb106c9"

PAGES = ("README.md", "labs/README.md", "reports/README.md")
INIT = "speedups/__init__.py"
MODULES = ("adaptive", "flight", "intervals", "queries", "race", "ranges")
CLIENTS = (INIT, "examples/utilization.py", "examples/window_stats.py") + tuple(
    f"tests/test_{name}.py" for name in (*MODULES, "numpy_ranges"))
SOURCES = frozenset(PAGES + CLIENTS + tuple(f"speedups/{m}.py" for m in MODULES))

_LINK = re.compile(r"\]\(([A-Za-z0-9_./-]+)(?:#[^()\s]*)?\)")
_IMPORT = re.compile(r"from (speedups|(?:speedups)?\.\w+) import ([\w, ]+)", re.ASCII)
_DEF = re.compile(r"(?:class|def) (\w+)\b", re.ASCII)


def link_manifest(page, read):
    """List each direct local link target once, with its Git object ID."""
    body = read("text:" + page)
    if type(body) is not str:
        return None
    base = posixpath.dirname(page)
    targets = set()
    for ref in _LINK.findall(body):
        if ref.startswith("/"):
            continue
        path = posixpath.normpath(posixpath.join(base, ref))
        if path != ".." and not path.startswith("../"):
            targets.add(path)
    lines = []
    for path in sorted(targets):
        oid = read("oid:" + path)
        lines.append(path + "\t" + (oid if type(oid) is str else "-"))
    return "\n".join(lines)


def _bindings(text):
    for line in text.splitlines():
        if line.startswith(("from speedups", "from .")) and (match := _IMPORT.fullmatch(line)):
            module = match[1].partition(".")[2]
            for name in match[2].split(","):
                if name.strip():
                    yield name.strip(), f"speedups/{module}.py" if module else None


def _definitions(text):
    result = {}
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith(("class ", "def ")) and (match := _DEF.match(line)):
            result[match[1]] = number
    return result


def import_jumps(client, read):
    """Locate the defining lines of imports, following package re-exports once."""
    body = read("text:" + client)
    if type(body) is not str:
        return None
    exports = None
    declarations = {}
    lines = []
    for name, path in _bindings(body):
        if path is None:
            if exports is None:
                package = read("text:" + INIT)
                exports = dict(_bindings(package)) if type(package) is str else {}
            path = exports.get(name)
        if path and path not in declarations:
            target = read("text:" + path)
            declarations[path] = _definitions(target) if type(target) is str else {}
        lineno = declarations[path].get(name, 0) if path else 0
        lines.append(f"{name}\t{path or '-'}\t{lineno}")
    return "\n".join(lines)


# All Git I/O and journal construction are outside the two evaluators.
def _history(repo):
    env = dict(PATH=os.environ.get("PATH", os.defpath), LC_ALL="C",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1",
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    if "SystemRoot" in os.environ:
        env["SystemRoot"] = os.environ["SystemRoot"]
    error = "Full local history required. For offline fixtures run check.py --synthetic."

    def git(*args, data=b""):
        try:
            return subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                                  input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env=env, check=True).stdout
        except (OSError, subprocess.CalledProcessError):
            raise RuntimeError(error) from None

    if not (repo / ".git").exists():
        raise RuntimeError(error)
    chain = git("rev-list", "--first-parent", TIP)
    if sha256(chain).hexdigest() != CHAIN:
        raise RuntimeError(error)
    previous, edits = {}, []
    for commit in reversed(chain.decode("ascii").splitlines()):
        tree = {}
        for row in git("ls-tree", "-r", "-t", "-z", "--full-tree", commit).split(b"\0"):
            if row:
                metadata, path = row.split(b"\t", 1)
                tree[path.decode("utf-8")] = metadata.split()[2].decode("ascii")
        edits.append({p: tree.get(p) for p in sorted(tree.keys() | previous.keys())
                      if tree.get(p) != previous.get(p)})
        previous = tree

    ids = sorted({oid for change in edits for p, oid in change.items() if p in SOURCES and oid})
    stream = BytesIO(git("cat-file", "--batch", data="".join(i + "\n" for i in ids).encode()))
    bodies = {}
    for oid in ids:
        header = stream.readline().split()
        if len(header) != 3 or header[:2] != [oid.encode(), b"blob"]:
            raise RuntimeError(error)
        raw = stream.read(int(header[2]))
        if len(raw) != int(header[2]) or stream.read(1) != b"\n":
            raise RuntimeError(error)
        bodies[oid] = raw.decode("utf-8")
    return edits, bodies


def _streams(edits, bodies):
    live, pages, clients = set(), [], []
    for change in edits:
        delta = {"oid:" + path: oid for path, oid in change.items()}
        for path, oid in change.items():
            if path in SOURCES:
                if oid is None:
                    live.discard(path)
                else:
                    live.add(path)
                delta["text:" + path] = None if oid is None else bodies[oid]
        pages.append((delta, sorted(live.intersection(PAGES))))
        clients.append((delta.copy(), sorted(live.intersection(CLIENTS))))
    yield "n-link-manifests", link_manifest, {}, pages
    yield "n-import-jumps", import_jumps, {}, clients


def cases(seed, *, repo=None):
    """The seed is unused. Both views follow every commit in the same order."""
    root = Path(__file__).resolve().parents[3] if repo is None else Path(repo).resolve()
    yield from _streams(*_history(root))
