"""Yield verified Git blob replies individually from the existing batch reader."""
from collections.abc import Iterator

from pipe.reader import Reader, _GROUP, _OID, _receive


class Streaming(Reader):
    """Reader with a lazy, FIFO iterator for blobs. Use one caller at a time."""

    _pending = None

    def _idle(self):
        if self._proc is None:
            raise RuntimeError("use an open Reader context")
        if self._pending is not None:
            raise RuntimeError("finish the current batch of blob replies first")
        return self._proc

    def _fetch(self, ids, kind):
        self._idle()  # Also guard inherited read_many and root_tree.
        return super()._fetch(ids, kind)

    def _finish(self, cancel):
        # Even a normal context exit can abandon a large unread reply.
        cancel = cancel or self._pending is not None
        self._pending = None
        super()._finish(cancel)

    def iter_blobs(self, ids: list[bytes]) -> Iterator[bytes]:
        """Validate and snapshot IDs now. Issue a bounded group on first next()."""
        proc = self._idle()
        ids = tuple(ids)
        if any(type(oid) is not bytes or not _OID.fullmatch(oid) for oid in ids):
            raise ValueError("expected lowercase 40-hex Git IDs as bytes")
        return self._iterate(proc, ids)

    def _reply(self, proc, oid, last):
        if self._proc is not proc:
            raise RuntimeError("blob iterator belongs to a closed reader")
        body = _receive(proc.stdout, oid, b"blob")
        if last:
            self._pending = None
        return body

    def _iterate(self, proc, ids):
        owner = object()
        for i in range(0, len(ids), _GROUP):
            if self._idle() is not proc:
                raise RuntimeError("blob iterator belongs to a closed reader")
            group = ids[i:i + _GROUP]
            self._pending = owner
            try:
                proc.stdin.write(b"\n".join(group) + b"\n")
                proc.stdin.flush()
                self.requests += len(group)
                for j, oid in enumerate(group, 1):
                    # No generator local retains a yielded body. Release the pipe
                    # on the last reply, even if the caller never asks for EOF.
                    yield self._reply(proc, oid, j == len(group))
            except BaseException:
                # Includes GeneratorExit. A suspended iterator may outlive its
                # group or even its context, so only abort its own pending work.
                if self._pending is owner:
                    self._finish(True)
                raise
