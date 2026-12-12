"""One persistent Git process for online regular-Python-path snapshots."""

from contextlib import suppress
import os
from pathlib import Path
import re
import select
import subprocess


_EMPTY = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
_END = b"!delta-end!\n"
_OID = re.compile(rb"[0-9a-f]{40}")
_CHANGE = re.compile(rb":([0-7]{6}) ([0-7]{6}) ([0-9a-f]{40}) ([0-9a-f]{40}) [ADMT]")
_REGULAR = (b"100644", b"100755")


def _apply(chunks, expected_header, table):
    """Consume exactly one reply. A marker inside a path is ordinary data."""
    tail = bytearray()
    change = None
    for chunk in chunks:
        fields = chunk.split(b"\0")
        if len(fields) == 1:
            tail.extend(chunk)
        else:
            if tail:
                tail.extend(fields[0])
                fields[0] = bytes(tail)
            tail = bytearray(fields.pop())
            for field in fields:
                if expected_header is not None:
                    if field != expected_header:
                        raise ValueError("unexpected commit in Git reply")
                    expected_header = None
                elif change is None:
                    change = _CHANGE.fullmatch(field)
                    if not change:
                        raise ValueError("unexpected Git change header")
                else:
                    if not field:
                        raise ValueError("missing Git path")
                    if field.endswith(b".py"):
                        old, new, before, after = change.groups()
                        if table.get(field) != (before if old in _REGULAR else None):
                            raise ValueError("Git change disagrees with prior snapshot")
                        if new in _REGULAR:
                            table[field] = after
                        elif old in _REGULAR:
                            del table[field]
                    change = None
        # A legal path may start with _END and continue in the next chunk.
        # Only between complete records can this be the pass-through line.
        if change is None and tail == _END:
            if expected_header is not None:
                raise ValueError("missing commit in Git reply")
            return
    raise EOFError("Git exited before the end of a reply")


def _chunks(pipe, timeout):
    while True:
        if not select.select([pipe], [], [], timeout)[0]:
            raise TimeoutError("Git reply stalled")
        block = os.read(pipe.fileno(), 65536)
        if not block:
            return
        yield block


class Delta:
    """Return a fresh path->blob map for each requested SHA-1 commit.

    One sequential caller per context on POSIX. The process starts lazily.
    The calls counter is cumulative across uses of this instance.
    """

    def __init__(self, root: Path, *, timeout=30):
        self.root = Path(root).resolve()
        self.calls = 0
        self._timeout = timeout
        self._active = False
        self._proc = None
        self._last = None
        self._table = {}

    def __enter__(self):
        if self._active:
            raise RuntimeError("Delta context already open")
        self._active = True
        return self

    def _start(self, revision):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(self.root.parent),
                   GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        cmd = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
               "-C", str(self.root), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false",
               "diff-tree", "--stdin", "--always", "-z", "-r", "--raw", "--no-abbrev",
               "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color",
               _EMPTY, revision.decode("ascii"), "--", "*.py"]
        self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      env=env, bufsize=0)
        self.calls += 1

    def tree(self, revision: bytes) -> dict[bytes, bytes]:
        if not self._active:
            raise RuntimeError("use an open Delta context")
        if type(revision) is not bytes or not _OID.fullmatch(revision):
            raise ValueError("expected a lowercase 40-hex commit ID as bytes")
        try:
            if self._proc is None:
                # Git compares the two command-line operands before stdin.
                self._start(revision)
                request, header = _END, None
            else:
                # Override the commit's real parents with our last response.
                request = revision + b" " + self._last + b"\n" + _END
                header = revision
            proc = self._proc
            if proc.stdin.write(request) != len(request):
                raise BrokenPipeError("incomplete Git request")
            _apply(_chunks(proc.stdout, self._timeout), header, self._table)
            self._last = revision
            return self._table.copy()
        except BaseException:
            self._finish(True)
            raise

    def _finish(self, cancel):
        proc, self._proc = self._proc, None
        self._active = False
        self._last = None
        self._table.clear()
        if proc is None:
            return
        try:
            if cancel:
                return
            proc.stdin.close()
            code = proc.wait(timeout=self._timeout)
            if code:
                raise subprocess.CalledProcessError(code, proc.args)
            if proc.stdout.read(1):
                raise ValueError("unexpected trailing Git output")
        finally:
            if proc.poll() is None:
                with suppress(ProcessLookupError):
                    proc.kill()
            with suppress(OSError):
                proc.stdin.close()
            proc.stdout.close()
            proc.wait()

    def __exit__(self, exc_type, exc, tb):
        self._finish(exc_type is not None)
