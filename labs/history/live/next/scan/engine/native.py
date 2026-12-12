"""Read verified Git Python inventories with a trusted local LF/TAB library."""
from __future__ import annotations

import argparse
from hashlib import sha1
import json
from pathlib import Path
import re
import sys

NEXT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NEXT), str(NEXT.parent), str(NEXT.parent.parent / "restart")]
from chunks.chunks import Chunked, _BLOCK, _SMALL
from pipe.reader import _HEADER
from scan.scanner import Scanner
from snapshot import encode
from trees.trees import advance


class Native(Chunked):
    """Keep the batch protocol and lifetime guards of the counts-only reader."""

    def __init__(self, root, scanner):
        super().__init__(root)
        self.scanner = scanner

    # Adapted from chunks/chunks.py. Only the two counters in readinto change.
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
                # Exclude the packet terminator and ignore stale bytes on short reads.
                target = buf if left >= _BLOCK else view[:left]
                n = stream.readinto(target)
                if not n or n < 0 or n > len(target):
                    raise ValueError(f"truncated Git object {oid!r}")
                digest.update(buf if n == _BLOCK else view[:n])
                if n >= _SMALL:
                    lf, tab = self.scanner.count(buf, n)
                    lines += lf
                    tabs += tab
                else:
                    lines += buf.count(10, 0, n)
                    tabs += buf.count(9, 0, n)
                left -= n
            lines += buf[n - 1] != 10

        if stream.read(1) != b"\n":
            raise ValueError(f"misframed Git object {oid!r}")
        if digest.hexdigest().encode("ascii") != oid:
            raise ValueError(f"Git object ID mismatch for {oid!r}")
        return [size, lines, tabs]


def stream(root, job, plan, revisions):
    """The chunks path of limits/worker.py, with plan naming the library."""
    if job != "lines":
        raise ValueError("this worker supports lines only")
    trees = {}
    previous = {}
    with Native(root, Scanner(plan)) as src:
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
    parser.add_argument("--plan", type=Path, required=True, help="trusted scan shared library")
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
