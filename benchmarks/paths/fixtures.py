"""Local, reproducible file-tree shapes and the Markdown target inventory."""
from contextlib import contextmanager
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
from urllib.parse import unquote

HISTORY = {
    "early": ("7dcd5d357cf0e5ba598617a386a899664e44ed0a", 646, 134, 706, 579),
    "middle": ("5b33905679d788483e90c11cb14e45f6034b2053", 2674, 718, 3862, 2429),
    "late": ("04fff454477712fb114aefa1ddb41d044ab47a67", 5619, 1725, 5610, 3749),
}
SYNTHETIC = ("sparse", "hot", "missing")
CASES = tuple(HISTORY) + SYNTHETIC
FOLDERS = ("reports", "docs", "labs", "benchmarks", "examples", "tools", "speedups", "")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def git(repo, *args):
    env = dict(PATH=os.environ["PATH"], LC_ALL="C", GIT_ALLOW_PROTOCOL="",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0",
               GIT_TERMINAL_PROMPT="0")
    return subprocess.check_output(
        ["git", "-C", repo, "-c", "core.attributesFile=" + os.devnull,
         "-c", "core.autocrlf=false", *args], env=env, timeout=120)


def historical(repo, revision, root):
    """Create regular file names and exact Markdown contents. Never unpack tar paths."""
    import io
    listing = git(repo, "ls-tree", "-r", "-z", "--full-tree", revision)
    markdown = {}
    for row in listing.removesuffix(b"\0").split(b"\0"):
        info, raw = row.split(b"\t", 1)
        mode, kind, oid = info.split()
        name = raw.decode("utf-8")
        require(kind == b"blob" and mode in (b"100644", b"100755")
                and all(s not in ("", ".", "..", ".git") for s in name.split("/")),
                "unsupported source entry")
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if name.endswith(".md"):
            markdown[name] = oid.decode("ascii")
        else:
            path.touch(exist_ok=False)

    data = git(repo, "archive", "--format=tar", revision, "--", ":(glob)**/*.md")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for item in archive:
            if item.isdir():
                continue
            require(item.isfile() and item.name in markdown, "unexpected Markdown archive entry")
            content = archive.extractfile(item).read()
            header = b"blob %d\0" % len(content)
            require(sha1(header + content).hexdigest() == markdown.pop(item.name),
                    "archive bytes differ from original Git blob")
            with (root / item.name).open("xb") as out:
                out.write(content)
    require(not markdown, "missing Markdown content")


def synthetic(name, root):
    """Sparse references, a repeated target, and a preview with missing outputs."""
    docs = root / "docs"
    docs.mkdir()
    if name == "sparse":
        for i in range(64):
            d = root / "assets" / f"set{i}"
            d.mkdir(parents=True)
            for j in range(16):
                (d / f"tile{j}.dat").touch()
        text = "[asset](../assets/set5/tile3.dat)\n[folder](../assets/set60/)\n"
    elif name == "hot":
        (root / "Field notes.md").touch()
        text = "".join(f"[section {n}](../Field%20notes.md#item-{n})\n" for n in range(2048))
    elif name == "missing":
        for i in range(32):
            (root / "out" / f"set{i}").mkdir(parents=True)
        text = "".join(f"[draft {n}](../out/set{n % 64}/file{n}.html)\n" for n in range(1024))
    else:
        raise ValueError("unknown fixture")
    (docs / "index.md").write_text(text, encoding="utf-8")


@contextmanager
def fixture(name, repo):
    require(os.name == "posix", "this trial uses POSIX path rules")
    with tempfile.TemporaryDirectory(prefix="paths-") as temp:
        root = Path(temp).resolve() / "tree"
        root.mkdir()
        if name in HISTORY:
            historical(repo, HISTORY[name][0], root)
        else:
            synthetic(name, root)
        yield root


def pages(root):
    for folder in FOLDERS:
        source = root / folder
        paths = source.rglob("*.md") if folder else source.glob("*.md")
        for page in sorted(paths):
            if not any(p.startswith(".") for p in page.relative_to(root).parts):
                yield page


def links(root):
    # Keep the original label for diagnostics and fingerprinting.
    for page in pages(root):
        text = page.read_text(encoding="utf-8")
        for label in re.findall(r"(?<!!)\]\(([^#()\s]*)(?:#[^)]*)?\)", text):
            if not label or ":" in label:
                continue
            yield page, label, page.parent, unquote(label)


def inventory(name, root):
    tree = sha256()
    files = dirs = total = 0
    for item in sorted(root.rglob("*")):
        rel = item.relative_to(root).as_posix().encode()
        require(not item.is_symlink(), "unexpected symlink in timed tree")
        if item.is_dir():
            dirs += 1
            tree.update(b"d\0" + rel + b"\0")
        else:
            files += 1
            content = item.read_bytes()
            total += len(content)
            tree.update(b"f\0" + rel + b"\0" + sha256(content).digest())
    targets, labels = [], sha256()
    for page, label, base, text in links(root):
        require(not text.startswith("/") and "\0" not in text, "relative names only")
        record = [page.relative_to(root).as_posix(), label, text]
        labels.update(json.dumps(record, ensure_ascii=True).encode("ascii") + b"\n")
        targets.append((base, text))
    meta = dict(files=files, dirs=dirs, pages=sum(1 for _ in pages(root)), page_bytes=total,
                links=len(targets), unique=len(set(targets)), tree=tree.hexdigest(),
                labels=labels.hexdigest())
    if name in HISTORY:
        require((files, meta["pages"], len(targets), meta["unique"]) == HISTORY[name][1:],
                "historical count drift")
    return tuple(targets), meta


def describe(name, root):
    from controls import normal
    pairs, meta = inventory(name, root)
    resolve = normal(root)
    answers = tuple(resolve(*x) for x in pairs)
    require(all(answers) if name != "missing" else not any(answers), "unexpected references")
    meta["matches"] = sum(answers)
    meta["answers"] = sha256(bytes(answers)).hexdigest()
    return pairs, meta, answers


def digest(obj):
    return sha256(json.dumps(obj, ensure_ascii=True, allow_nan=False, sort_keys=True,
                             separators=(",", ":")).encode("ascii")).hexdigest()


# Digests of the complete metadata (tree, ordered labels, Boolean sequence and sizes).
EXPECTED = {
    "early": "d197a18288f131fca832479bddf72c56be402ab2f6347f5b8b3f33212dec53da",
    "middle": "384dd5a88118db9d66c8d09bd6858abab89c5c2c4ec0ad0ddb57bbba34a001f2",
    "late": "d531597aeafd220aa8743cc18ede3330e97d3c304e3c08bb8ed7fb14efd8089c",
    "sparse": "a072b7f6ee97558ede8e65f7916324630d2f5e8eef5c532edacb35c8d806641a",
    "hot": "415506834da74db591dbdd9644f638dff073787e325a22d3e012d6795258fbb9",
    "missing": "c7973aeaed8ea9d32235c9f935929199b1e86802a50e3ac1ead3dbfbb4afa067",
}
