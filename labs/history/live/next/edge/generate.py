"""Produce local, deterministic SHA-1 histories without checking out any files."""

import os
from pathlib import Path
import re
import subprocess


CASES = ("metadata", "directories", "transfer")
_REVISIONS = 8
_NAMES = 20_000
_NODES = 1_024
_FILES = 32
_FILE_BYTES = 4 * 1024 * 1024
_CHUNK = (b"#" + b"." * 126 + b"\n") * 512  # 64 KiB of 128-byte comment lines.


def _inline(write, path, body):
    write(f"M 100644 inline {path}\ndata {len(body)}\n".encode("ascii"))
    write(body)
    write(b"\n")


def _small_python(write, step):
    if step == 0:
        _inline(write, "base.py", b"def base():\n    return 10\n")
        _inline(write, "unit.py", b"def unit():\n    return 1\n")
    code = f"def revision_{step}():\n    return {step}\n".encode("ascii")
    _inline(write, "revision.py", code + b"# tick\n" * step)


def _metadata(write, step):
    # One edit suffices to invalidate the whole immediate directory.
    ids = range(_NAMES) if step == 0 else ((37 * step) % _NAMES,)
    for i in ids:
        body = f'{{"id":{i},"edition":{step}}}\n'.encode("ascii")
        _inline(write, f"catalog/asset_{i:05d}.json", body)


def _directories(write, step):
    # No two leaf trees have the same content, even under matching names.
    for i in range(_NODES):
        name = f"telemetry/site_{i // 64:02d}/node_{i:04d}/reports/daily/current/sample.tsv"
        _inline(write, name, f"{i}\t{step}\n".encode("ascii"))


def _transfer(write, step):
    for i in range(_FILES):
        path = f"part_{i // 4:02d}/payload_{i:02d}.py"
        write(f"M 100644 inline {path}\ndata {_FILE_BYTES}\n".encode("ascii"))
        # Header width is independent of revision. Extra comment lines change
        # physical line counts, and the function name changes each outline.
        code = f"def task_{i:02d}_{step}():\n    return {step}\n".encode("ascii")
        header = code + b"# tick\n" * step + b"#"
        write(header.ljust(255, b".") + b"\n")
        blocks, tail = divmod(_FILE_BYTES - 256, len(_CHUNK))
        for _ in range(blocks):
            write(_CHUNK)
        write(_CHUNK[:tail])
        write(b"\n")  # Git framing outside the declared blob body.


def _history(write, case):
    for step in range(_REVISIONS):
        write(f"commit refs/heads/main\nmark :{step + 1}\n".encode("ascii"))
        stamp = 1_700_000_000 + step
        write(f"committer Fixture <fixture@example.invalid> {stamp} +0000\n".encode("ascii"))
        message = f"{case} snapshot {step}\n".encode("ascii")
        write(f"data {len(message)}\n".encode("ascii"))
        write(message)
        write(b"\n")
        if step:
            write(f"from :{step}\n".encode("ascii"))
        if case == "transfer":
            _transfer(write, step)
        else:
            _small_python(write, step)
            if case == "metadata":
                _metadata(write, step)
            else:
                _directories(write, step)
        write(b"\n")
    write(b"done\n")


def create(root: Path, case: str) -> list[str]:
    """Create a bare repository in a new or empty directory, oldest ID first."""
    if case not in CASES:
        raise ValueError(f"unknown fixture {case!r}")
    root = Path(root)
    if root.is_symlink():
        raise ValueError("expected a directory without symlink indirection")
    root.mkdir(parents=True, exist_ok=True)
    if any(root.iterdir()):
        raise FileExistsError(f"nonempty directory {root}")
    root = root.resolve()
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(root.parent),
               LC_ALL="C", TZ="UTC")
    git = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
           "-C", str(root), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false",
           "-c", "gc.auto=0", "-c", "fastimport.unpackLimit=0"]
    subprocess.run([*git, "init", "-q", "--bare", "--object-format=sha1",
                    "--initial-branch=main", "--template="], env=env, check=True)
    command = [*git, "fast-import", "--quiet", "--done", "--depth=0",
               "--big-file-threshold=65536"]
    # Never spool the import stream. The pack is compressed by Git as it goes.
    with subprocess.Popen(command, stdin=subprocess.PIPE, env=env) as proc:
        _history(proc.stdin.write, case)
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, command)
    raw = subprocess.check_output([*git, "rev-list", "--reverse", "--first-parent",
                                   "refs/heads/main"], env=env)
    ids = raw.decode("ascii").splitlines()
    if len(ids) != _REVISIONS or any(not re.fullmatch("[0-9a-f]{40}", oid) for oid in ids):
        raise ValueError("unexpected Git history")
    return ids
