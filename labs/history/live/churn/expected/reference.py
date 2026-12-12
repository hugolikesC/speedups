"""Independent full reads of the eight synthetic Git snapshots."""
import ast
from hashlib import sha1
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryFile


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def object_id(kind, body):
    digest = sha1(kind + b" " + str(len(body)).encode("ascii") + b"\0", usedforsecurity=False)
    digest.update(body)
    return digest.hexdigest().encode("ascii")


def listing(raw):
    """Rebuild tree IDs from Git's raw entry order, retaining only blob IDs."""
    files, children, expected = {}, {b"": []}, {}
    require(raw.endswith(b"\0"), "incomplete listing")
    for record in raw.split(b"\0")[:-1]:
        head, path = record.split(b"\t", 1)
        mode, kind, oid = head.split()
        parent, _, name = path.rpartition(b"/")
        require(parent in children and name and path not in files and path not in children,
                "missing parent or duplicate path")
        if (mode, kind) == (b"040000", b"tree"):
            children[path] = []
            expected[path] = oid
            mode = b"40000"  # Raw Git tree bodies omit the leading zero.
        else:
            require(mode in (b"100644", b"100755") and kind == b"blob" and path.endswith(b".py"),
                    "expected only regular Python files")
            files[path] = oid
        children[parent].append(mode + b" " + name + b"\0" + bytes.fromhex(oid.decode("ascii")))
    require(len(files) == len(set(files.values())) == 32, "expected 32 distinct blobs")
    dirs = {p.rpartition(b"/")[0] for p in files}
    require(len(dirs) == 8 and b"" not in dirs, "expected files in eight directories")
    for path, oid in expected.items():
        require(object_id(b"tree", b"".join(children[path])) == oid, "subtree ID mismatch")
    return files, object_id(b"tree", b"".join(children[b""]))


def receive(stream, oid, kind, size=None):
    header = stream.readline(128)
    fields = header.split()
    require(len(fields) == 3 and fields[:2] == [oid, kind] and fields[2].isdigit(),
            "missing object or unexpected batch header")
    length = int(fields[2])
    require(size is None or length == size, "unexpected file size")
    body = stream.read(length)
    require(len(body) == length and stream.read(1) == b"\n", "truncated object")
    require(object_id(kind, body) == oid, "object ID mismatch")
    return body


def checks(body):
    lines = [len(body), body.count(b"\n") + int(bool(body) and not body.endswith(b"\n")),
             body.count(b"\t")]
    try:
        module = ast.parse(body, filename="<blob>")
    except SyntaxError as err:
        return lines, ["syntax", err.msg, err.lineno, err.offset]
    kinds = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    outline = [[type(node).__name__, node.name, node.lineno]
               for node in module.body if type(node) in kinds]
    return lines, ["ok", len(module.body), outline]


def reference(root: Path, ids: list[str], size: int, width: int) -> dict:
    """Require the prescribed churn and return both jobs as JSON lines in revision order."""
    require(type(size) is int and size in (4096, 131072, 1048576), "invalid size")
    require(type(width) is int and width in (1, 32), "invalid width")
    require(len(ids) == 8 and all(type(c) is str and re.fullmatch("[0-9a-f]{40}", c) for c in ids)
            and len(set(ids)) == 8, "expected eight distinct full commit IDs")
    root = Path(root).resolve()
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(root.parent),
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    git = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
           "-C", str(root), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false"]
    answers = {"lines": [], "structure": []}
    previous, seen = {}, set()
    for rev in ids:
        raw = subprocess.check_output([*git, "ls-tree", "--full-tree", "-rtz", rev], env=env)
        files, tree = listing(raw)
        if previous:
            require(previous.keys() == files.keys(), "different paths")
        edited = [oid for p, oid in files.items() if previous.get(p) != oid]
        require(len(edited) == (width if previous else 32), "different edit count")
        require(seen.isdisjoint(edited), "an edit reused an earlier blob")
        seen.update(edited)
        previous = files
        paths = sorted(files)
        rows = {"lines": [], "structure": []}
        # Spool only the request IDs. Never capture a tree of bodies in one buffer.
        with TemporaryFile() as requests:
            requests.write(rev.encode("ascii") + b"\n")
            requests.writelines(files[p] + b"\n" for p in paths)
            requests.seek(0)
            with subprocess.Popen([*git, "cat-file", "--batch"], env=env,
                                  stdin=requests, stdout=subprocess.PIPE) as gitproc:
                out = gitproc.stdout
                commit = receive(out, rev.encode("ascii"), b"commit")
                require(commit.startswith(b"tree " + tree + b"\n"), "root tree ID mismatch")
                for path in paths:
                    counts, outline = checks(receive(out, files[path], b"blob", size))
                    rows["lines"].append([path.hex(), counts])
                    rows["structure"].append([path.hex(), outline])
                require(not out.read(1) and gitproc.wait() == 0, "unexpected batch output or status")
        for job, entries in rows.items():
            text = json.dumps(entries, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            answers[job].append(text.encode("ascii") + b"\n")
    return answers
