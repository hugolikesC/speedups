"""Read local SHA-1 Git objects through one persistent batch process."""
from contextlib import suppress
from hashlib import sha1
import os
from pathlib import Path
import re
import select
import subprocess
import sys

_OID = re.compile(rb"[0-9a-f]{40}")
_HEADER = re.compile(rb"([0-9a-f]{40}) (commit|tree|blob) (0|[1-9][0-9]*)\n")
_TREE = re.compile(rb"tree ([0-9a-f]{40})\n")
# Only send another group after every reply to the preceding one has arrived.
_GROUP = max(1, min(64, getattr(select, "PIPE_BUF", 0) // 41))


def _receive(stream, oid, kind):
    header = stream.readline(128)
    if header == oid + b" missing\n":
        raise ValueError(f"missing Git object {oid!r}")
    fields = _HEADER.fullmatch(header)
    if not fields or fields[1] != oid or fields[2] != kind:
        raise ValueError(f"unexpected response for {kind!r} {oid!r}: {header!r}")
    size = int(fields[3])
    if size > sys.maxsize:
        raise ValueError("unrepresentable Git object size")
    data = stream.read(size)
    if len(data) != size or stream.read(1) != b"\n":
        raise ValueError(f"truncated or misframed Git object {oid!r}")
    digest = sha1(kind + b" " + fields[3] + b"\0", usedforsecurity=False)
    digest.update(data)
    if digest.hexdigest().encode("ascii") != oid:
        raise ValueError(f"Git object ID mismatch for {oid!r}")
    return data


class Reader:
    """One synchronous stream per context, with cumulative request and launch counts."""

    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.calls = self.requests = 0
        self._proc = None

    def __enter__(self):
        if self._proc is not None:
            raise RuntimeError("reader already open")
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(self.root.parent),
                   GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        cmd = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
               "-C", str(self.root), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false",
               "cat-file", "--batch"]
        self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)
        self.calls += 1
        return self

    def _finish(self, cancel):
        proc, self._proc = self._proc, None
        if proc is None:
            return
        try:
            if not cancel:
                proc.stdin.close()
                if proc.stdout.read(1) or proc.wait():
                    raise RuntimeError("unexpected final output or status from git cat-file")
        finally:
            # A failed group can leave Git blocked writing a large unread reply.
            if proc.poll() is None:
                proc.kill()
            with suppress(OSError):
                proc.stdin.close()
            proc.stdout.close()
            proc.wait()

    def __exit__(self, exc_type, exc, tb):
        self._finish(exc_type is not None)

    def _fetch(self, ids, kind):
        proc = self._proc
        if proc is None:
            raise RuntimeError("use an open Reader context")
        if any(type(oid) is not bytes or not _OID.fullmatch(oid) for oid in ids):
            raise ValueError("expected lowercase 40-hex Git IDs as bytes")
        result = []
        try:
            for i in range(0, len(ids), _GROUP):
                group = ids[i:i + _GROUP]
                proc.stdin.write(b"\n".join(group) + b"\n")
                proc.stdin.flush()
                self.requests += len(group)
                result.extend(_receive(proc.stdout, oid, kind) for oid in group)
        except BaseException:
            self._finish(True)
            raise
        return result

    def root_tree(self, commit: bytes) -> bytes:
        """Read a commit and return the tree ID from its first header."""
        raw, = self._fetch([commit], b"commit")
        match = _TREE.fullmatch(raw[:46])
        if not match:
            self._finish(True)
            raise ValueError("invalid first tree header in Git commit")
        return match[1]

    def read_many(self, ids: list[bytes], kind: str) -> list[bytes]:
        """Read a list of tree or blob bodies in order, including duplicates."""
        if kind not in ("tree", "blob"):
            raise ValueError("expected tree or blob")
        return self._fetch(ids, kind.encode("ascii"))
