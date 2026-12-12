"""Cross-check the published Git outputs without the measured reader or checker."""
import argparse
import ast
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import platform
import subprocess

HERE = Path(__file__).resolve().parent


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def tree(git, revision):
    table = {}
    raw = git("ls-tree", "--full-tree", "-rz", revision)
    for entry in raw.split(b"\0")[:-1]:
        fields, path = entry.split(b"\t", 1)
        mode, kind, oid = fields.split()
        if mode.startswith(b"100") and kind == b"blob" and path.endswith(b".py"):
            table[path] = oid
    return table


def examine(src):
    try:
        mod = ast.parse(src, filename="<blob>")
    except SyntaxError as exc:
        outline = ["syntax", exc.msg, exc.lineno, exc.offset]
    else:
        kinds = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        defs = [[node.__class__.__name__, node.name, node.lineno] for node in mod.body
                if type(node) in kinds]
        outline = ["ok", len(mod.body), defs]
    count = len(src.split(b"\n")) - int(src.endswith(b"\n") or not src)
    return {"structure": outline, "lines": [len(src), count, sum(c == 9 for c in src)]}


def contents(git, ids):
    raw = git("cat-file", "--batch", data=b"".join(i + b"\n" for i in ids))
    values = {}
    pos = 0
    for i in ids:
        end = raw.index(10, pos)
        oid, kind, count = raw[pos:end].split()
        require(oid == i and kind == b"blob", "unexpected object")
        pos = end + 1 + int(count) + 1
        src = raw[end + 1:pos - 1]
        require(raw[pos - 1] == 10 and len(src) == int(count), "truncated blob")
        canonical = b"blob " + count + b"\0" + src
        require(sha1(canonical).hexdigest().encode() == oid, "different blob ID")
        values[i] = examine(src)
    require(pos == len(raw), "extra blob data")
    return values


def fingerprint(raw):
    return [len(raw), sha256(raw).hexdigest()]


def rebuild(root):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(root.parent),
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    def git(*args, data=None):
        return subprocess.check_output(
            ["git", "--no-optional-locks", "--no-replace-objects", "-c", "protocol.allow=never",
             "-c", "core.fsmonitor=false", *args], input=data, cwd=root, env=env)

    record = json.loads((HERE / "results.json").read_bytes())
    require(record["python"] == platform.python_version()
            and record["implementation"] == platform.python_implementation(),
            "use the recorded Python version for parser comparisons")
    ids = (HERE / "revisions.txt").read_text(encoding="ascii").splitlines()
    actual = git("rev-list", "--max-count=16", "--first-parent", "--reverse", ids[-1])
    require(actual.decode("ascii").splitlines() == ids, "wrong first-parent history")
    tables = [tree(git, rev) for rev in ids]
    inputs = contents(git, sorted({oid for t in tables for oid in t.values()}))
    for job in ("lines", "structure"):
        saved = record["jobs"][job]
        chunks = []
        for t in tables:
            view = [[path.hex(), inputs[oid][job]] for path, oid in sorted(t.items())]
            chunks.append(json.dumps(view, separators=(",", ":")).encode() + b"\n")
        require(list(map(fingerprint, chunks)) == saved["snapshots"], job + " snapshots")
        require(fingerprint(b"".join(chunks)) == saved["all"], job + " complete output")
    print(f"Verified {len(inputs)} Git blob IDs and {2 * len(ids)} complete outputs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    rebuild(parser.parse_args().checkout.resolve())
