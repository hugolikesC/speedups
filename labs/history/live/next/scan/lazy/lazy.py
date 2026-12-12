"""Use a local LF/TAB library only once the stream justifies loading it."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

NEXT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NEXT), str(NEXT.parent), str(NEXT.parent.parent / "restart")]
from chunks.chunks import Chunked, _SMALL
from pipe.reader import _HEADER
from snapshot import encode
from trees.trees import advance

_LIMIT = 16 * 1024 * 1024
_MIN_HEADER = 40 + len(b" blob \n") + len(str(_SMALL))


class _Packet:
    """Replay the single bounded header read expected by both pinned counters."""

    __slots__ = ("header", "read", "readinto")

    def __init__(self, stream):
        self.header = stream.readline(128)
        self.read = stream.read
        self.readinto = stream.readinto

    def readline(self, size):
        return self.header


class Lazy(Chunked):
    """Use one reader and one shared scratch allocation throughout a stream."""

    def __init__(self, root, library):
        super().__init__(root)
        self.library = library
        self.remaining = _LIMIT
        self.scanner = self._native = None

    def _finish(self, cancel):
        self.remaining = _LIMIT
        self.scanner = self._native = None
        super()._finish(cancel)

    def _count(self, stream, oid):
        if self._native is not None:
            return self._native(self, stream, oid)

        packet = _Packet(stream)
        if len(packet.header) >= _MIN_HEADER:
            fields = _HEADER.fullmatch(packet.header)
            if fields and fields[1] == oid and fields[2] == b"blob":
                size = int(fields[3])
                if max(self.remaining, _SMALL) <= size <= sys.maxsize:
                    from scan.engine.native import Native
                    from scan.scanner import Scanner

                    self.scanner = Scanner(self.library)
                    self.remaining = 0
                    # Native._count uses just the Chunked scratch and scanner.
                    self._native = Native._count
                    return self._native(self, packet, oid)

        answer = super()._count(packet, oid)
        if answer[0] >= _SMALL:
            self.remaining -= answer[0]
        return answer


def stream(root, job, plan, revisions):
    """Follow limits/worker.py's chunks branch, optionally deferring native scans."""
    if job != "lines":
        raise ValueError("this worker supports lines only")
    trees = {}
    previous = {}
    reader = Chunked(root) if plan is None else Lazy(root, plan)
    with reader as src:
        for revision in revisions:
            if not re.fullmatch(rb"[0-9a-f]{40}", revision):
                raise ValueError("expected a full lowercase SHA-1 commit ID")
            root_id = src.root_tree(revision)
            table, trees, extra = advance(root_id, trees, lambda ids: src.read_many(ids, "tree"))
            ids = dict.fromkeys(table.values())
            missing = [oid for oid in ids if oid not in previous]
            current = {oid: previous[oid] for oid in ids if oid in previous}
            size = 0
            for oid, answer in zip(missing, src.iter_counts(missing), strict=True):
                size += answer[0]
                current[oid] = answer
            previous = current
            result = encode([[p.hex(), current[table[p]]] for p in sorted(table)])
            stats = dict(paths=len(table), checks=len(missing), payload_bytes=size,
                         git_total=src.calls, requests_total=src.requests, **extra)
            del table, missing, ids
            yield result, stats
            del result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--job", choices=("lines",), default="lines")
    parser.add_argument("--plan", type=Path, help="optional trusted scan library path")
    parser.add_argument("--stats", action="store_true")
    args = parser.parse_args()
    requests = (line.removesuffix(b"\n") for line in sys.stdin.buffer)
    for output, stats in stream(args.repo, args.job, args.plan, requests):
        if args.stats:
            print("live-work", json.dumps(stats, separators=(",", ":")), file=sys.stderr, flush=True)
        sys.stdout.buffer.write(output)
        sys.stdout.buffer.flush()
        del output


if __name__ == "__main__":
    main()
