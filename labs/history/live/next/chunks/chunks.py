"""Verified Git byte, physical-line and tab counts with bounded body storage."""
from collections.abc import Iterator
from hashlib import sha1
import sys

from pipe.reader import _GROUP, _HEADER, _OID
from stream.streaming import Streaming


_BLOCK = 64 * 1024
_SMALL = 8 * 1024


class Chunked(Streaming):
    """Add a counts-only iterator while preserving full-body and tree reads."""

    _scratch = None

    def _finish(self, cancel):
        self._scratch = None
        super()._finish(cancel)

    def iter_counts(self, ids: list[bytes]) -> Iterator[list[int]]:
        """Return [bytes, physical lines, tabs] for each blob ID in order."""
        proc = self._idle()
        ids = tuple(ids)
        if any(type(oid) is not bytes or not _OID.fullmatch(oid) for oid in ids):
            raise ValueError("expected lowercase 40-hex Git IDs as bytes")
        return self._counts(proc, ids)

    def _counts(self, proc, ids):
        # Share Streaming's reservation with inherited tree and body readers.
        owner = object()
        for i in range(0, len(ids), _GROUP):
            if self._idle() is not proc:
                raise RuntimeError("count iterator belongs to a closed reader")
            group = ids[i:i + _GROUP]
            self._pending = owner
            try:
                proc.stdin.write(b"\n".join(group) + b"\n")
                proc.stdin.flush()
                self.requests += len(group)
                for j, oid in enumerate(group, 1):
                    if self._proc is not proc:
                        raise RuntimeError("count iterator belongs to a closed reader")
                    answer = self._count(proc.stdout, oid)
                    if j == len(group):
                        self._pending = None
                    yield answer
            except BaseException:
                if self._pending is owner:
                    self._finish(True)
                raise

    def _count(self, stream, oid):
        header = stream.readline(128)
        if header == oid + b" missing\n":
            raise ValueError(f"missing Git object {oid!r}")
        fields = _HEADER.fullmatch(header)
        if not fields or fields[1] != oid or fields[2] != b"blob":
            raise ValueError(f"unexpected blob response for {oid!r}: {header!r}")
        size = int(fields[3])
        if size > sys.maxsize:
            raise ValueError("unrepresentable Git object size")
        digest = sha1(b"blob " + fields[3] + b"\0", usedforsecurity=False)

        if size < _SMALL:
            data = stream.read(size)
            if len(data) != size:
                raise ValueError(f"truncated Git object {oid!r}")
            digest.update(data)
            lines = data.count(10) + (size > 0 and data[-1] != 10)
            tabs = data.count(9)
        else:
            if self._scratch is None:
                self._scratch = bytearray(_BLOCK)
            buf = self._scratch
            view = memoryview(buf)
            left = size
            lines = tabs = 0
            while left:
                # Never include the packet terminator. Short reads are legal.
                target = buf if left >= _BLOCK else view[:left]
                n = stream.readinto(target)
                if not n or n < 0 or n > len(target):
                    raise ValueError(f"truncated Git object {oid!r}")
                digest.update(buf if n == _BLOCK else view[:n])
                lines += buf.count(10, 0, n)
                tabs += buf.count(9, 0, n)
                left -= n
            lines += buf[n - 1] != 10

        if stream.read(1) != b"\n":
            raise ValueError(f"misframed Git object {oid!r}")
        if digest.hexdigest().encode("ascii") != oid:
            raise ValueError(f"Git object ID mismatch for {oid!r}")
        return [size, lines, tabs]
