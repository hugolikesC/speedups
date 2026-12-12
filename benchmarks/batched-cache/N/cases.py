"""Review pages and offline guide archives from a pinned public Git history."""

from binascii import crc32
from hashlib import sha1, sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from types import MappingProxyType

TIP = "9a7e8c882e0beea5e2231cc3ed834f999b0b9808"
INVENTORY = "41e70df2fe0a8f57a70b4693feea4bdc3fa064d6a668917a000a966aa94032e8"
CATALOG = "labs/catalog.json"
PATHS = ("README.md", ":(glob)docs/*.md", ":(glob)reports/*.md", CATALOG,
         "labs/README.md", ":(glob)labs/*/README.md", ":(glob)labs/*/SUMMARY.md")
PAGE_SIZE = 25
UNAVAILABLE = "Pinned Git history unavailable. Use a full local checkout or check.py --synthetic."


def _git(root, *args, data=b""):
    env = dict(PATH=os.environ.get("PATH", os.defpath), LC_ALL="C",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1",
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    if "SystemRoot" in os.environ:
        env["SystemRoot"] = os.environ["SystemRoot"]
    if not (root / ".git").exists():
        raise RuntimeError(UNAVAILABLE)
    try:
        return subprocess.run(["git", "--no-replace-objects", "-C", str(root), *args],
                              input=data, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        raise RuntimeError(UNAVAILABLE) from None


def _history(root):
    raw = _git(root, "log", "--first-parent", "--reverse", "--format=@%H",
               "--root", "--raw", "--no-abbrev", "--no-renames", "--no-color",
               "--no-show-signature", "--no-notes", "--no-decorate",
               "--no-ext-diff", "--no-textconv", TIP, "--", *PATHS)
    history = []
    empty = "0" * 40
    for row in raw.decode("ascii").splitlines():
        if row.startswith("@"):
            history.append((row[1:], []))
        elif row:
            fields, path = row.split("\t")
            _, _, old, new, _ = fields.split()
            history[-1][1].append((path, "" if old == empty else old, "" if new == empty else new))
    for _, edits in history:
        edits.sort()
    manifest = json.dumps(history, separators=(",", ":")).encode("ascii")
    if sha256(manifest).hexdigest() != INVENTORY:
        raise RuntimeError(UNAVAILABLE)
    return history


def _blobs(root, history):
    ids = sorted({oid for _, edits in history for _, old, new in edits
                  for oid in (old, new) if oid})
    batch = "".join(oid + "\n" for oid in ids).encode("ascii")
    raw = BytesIO(_git(root, "cat-file", "--batch", data=batch))
    blobs = {}
    for oid in ids:
        fields = raw.readline().split()
        if len(fields) != 3 or fields[:2] != [oid.encode(), b"blob"]:
            raise RuntimeError(UNAVAILABLE)
        size = fields[2]
        body = raw.read(int(size))
        digest = sha1(b"blob " + size + b"\0" + body, usedforsecurity=False)
        if raw.read(1) != b"\n" or digest.hexdigest() != oid:
            raise RuntimeError(UNAVAILABLE)
        blobs[oid] = body
    return blobs


def _reviews(history):
    # Newest commit first. Keep both sides of each changed path on one page.
    rows = [[oid for oid in (old, new) if oid] for _, edits in reversed(history)
            for path, old, new in edits if path.endswith(".md")]
    return [[oid for row in rows[i:i + PAGE_SIZE] for oid in row]
            for i in range(0, len(rows), PAGE_SIZE)]


def _guides(history):
    files, archives = {}, []
    for _, edits in history:
        for path, old, new in edits:
            if files.get(path, "") != old:
                raise ValueError("noncontiguous history")
            if new:
                files[path] = new
            else:
                del files[path]
        if any(path == CATALOG and new for path, _, new in edits):
            archives.append([files[p] for p in sorted(files) if p.startswith("labs/")])
    return archives


def _streams(history, blobs):
    contents = MappingProxyType(dict(blobs))

    def lines(oid):
        data = contents.get(oid)
        if data is None:
            return None
        return data.count(b"\n") + int(bool(data) and data[-1] != 10)

    def checksum(oid):
        data = contents.get(oid)
        return None if data is None else crc32(data)

    yield "n-review-lines", lines, _reviews(history)
    yield "n-guide-crc", checksum, _guides(history)


def cases(seed, *, repo=None):
    """The seed is unused. Git reads and input construction precede evaluation."""
    root = Path(__file__).resolve().parents[3] if repo is None else Path(repo).resolve()
    history = _history(root)
    yield from _streams(history, _blobs(root, history))
