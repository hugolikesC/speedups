"""Read only the pinned Markdown blobs from an existing local Git database or source tree."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import subprocess

REVISION = "c6df6b581edf1bdd4b9f9fbedf5dd04d752cb649"
ROOT = Path(__file__).resolve().parent
COUNT = 2983
SIZE = 15_402_531


def need(test, message):
    if not test:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def from_git(repo):
    """No checkout, filters, worktree reads, transports or lazy fetch of missing objects."""
    env = dict(PATH=os.environ.get("PATH", os.defpath), GIT_NO_LAZY_FETCH="1",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_ALLOW_PROTOCOL="", GIT_NO_REPLACE_OBJECTS="1", LC_ALL="C")
    cmd = ["git", "-c", "protocol.allow=never", "-C", str(repo)]

    def git(*args, data=None):
        result = subprocess.run([*cmd, *args], input=data, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
        need(result.returncode == 0, "pinned Git objects unavailable, use a local --tree")
        return result.stdout

    names = {}
    for row in git("ls-tree", "-rz", "--full-tree", REVISION).split(b"\0"):
        if not row.endswith(b".md"):
            continue
        meta, path = row.split(b"\t", 1)
        mode, kind, key = meta.split()
        need((mode, kind) == (b"100644", b"blob"), "unexpected Markdown mode")
        names[path.decode("ascii")] = key
    keys = tuple(dict.fromkeys(names.values()))
    need(len(names) == COUNT and len(keys) > 0, "pinned Markdown inventory changed")
    stream = BytesIO(git("cat-file", "--batch", data=b"".join(key+b"\n" for key in keys)))
    values = {}
    for key in keys:
        fields = stream.readline().split()
        need(len(fields) == 3 and fields[:2] == [key, b"blob"], "missing local Markdown blob")
        size = int(fields[2])
        values[key] = stream.read(size)
        need(len(values[key]) == size and stream.read(1) == b"\n", "bad Git object length")
    need(not stream.read(1), "unexpected extra object")
    return {name: values[key] for name, key in sorted(names.items())}


def manifest(files):
    need(len(files) == COUNT and sum(map(len, files.values())) == SIZE, "wrong corpus size")
    return dict(revision=REVISION, files={name: digest(data) for name, data in files.items()})


def from_tree(tree, inventory):
    root = tree.resolve(strict=True)
    files = {}
    for name in inventory["files"]:
        parts = PurePosixPath(name).parts
        path = root.joinpath(*parts)
        need(path.is_relative_to(root) and path.resolve(strict=True) == path and path.is_file(),
             "expected ordinary Markdown files inside the snapshot")
        files[name] = path.read_bytes()
    return files


PIN = "b6514227dadec59d71395b2720af5198504e0d3ba1c07889a1832f2cb2d3cf87"


def inventory():
    raw = (ROOT / "corpus.json").read_bytes()
    need(digest(raw) == PIN, "pinned Markdown manifest changed")
    data = json.loads(raw)
    need(data["revision"] == REVISION and len(data["files"]) == COUNT, "wrong document set")
    return data


def documents(tree=None, repository=None):
    data = inventory()
    files = from_tree(tree, data) if tree is not None else from_git(repository or Path.cwd())
    need(manifest(files) == data, "pinned Markdown bytes changed")
    return {path: text.decode("utf-8") for path, text in files.items()}
