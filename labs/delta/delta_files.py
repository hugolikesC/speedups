"""Pack, restore or compare local files. Output paths must be new."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

if __package__:
    from . import byte_delta, paged, version_log
else:
    import byte_delta
    import paged
    import version_log


def pack(before: bytes, after: bytes, log: bool = False, *, pages: bool = False) -> bytes:
    """Select one of three formats. Arbitrary files use BDL1 by default."""
    if pages:
        if log:
            raise ValueError("Select either page or log encoding")
        return paged.diff(paged.Snapshot.from_bytes(before), paged.Snapshot.from_bytes(after))
    if log:
        return version_log.diff(version_log.load(before), version_log.load(after))
    return byte_delta.encode(before, after)


def apply(before: bytes, patch: bytes, limit: int) -> bytes:
    if patch.startswith(b"JLD1"):
        base = version_log.load(before)
        return version_log.restore(base, patch, max_bytes=limit).dump()
    if patch.startswith(b"PGD1"):
        return paged.restore(paged.Snapshot.from_bytes(before), patch, max_bytes=limit).dump()
    if patch.startswith(b"BDL1"):
        return byte_delta.decode(before, patch, max_output_size=limit)
    raise ValueError("Unknown patch format")


def compare(left, right) -> bool:
    """Exact streaming comparison of two binary files."""
    while True:
        a = left.read(1 << 20)
        b = right.read(1 << 20)
        if a != b:
            return False
        if not a:
            return True


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("pack", help="write a delta against a base file")
    mode = create.add_mutually_exclusive_group()
    mode.add_argument("--paged", action="store_true", help="require files of equal length")
    mode.add_argument("--log", action="store_true", help="require compact JSON Lines")
    create.add_argument("base", type=Path)
    create.add_argument("target", type=Path)
    create.add_argument("patch", type=Path)
    restore = commands.add_parser("apply", help="reconstruct and verify a target")
    restore.add_argument("--max-bytes", type=int, default=byte_delta.DEFAULT_MAX_OUTPUT,
                         help="maximum decoded output size, default 64 MiB")
    restore.add_argument("base", type=Path)
    restore.add_argument("patch", type=Path)
    restore.add_argument("output", type=Path)
    check = commands.add_parser("compare", help="exit 0 for equality and 1 for difference")
    check.add_argument("left", type=Path)
    check.add_argument("right", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "compare":
            with args.left.open("rb") as a, args.right.open("rb") as b:
                same = compare(a, b)
            print("equal" if same else "different")
            return 0 if same else 1
        if args.action == "pack":
            result = pack(args.base.read_bytes(), args.target.read_bytes(), args.log,
                          pages=args.paged)
            output = args.patch
        else:
            result = apply(args.base.read_bytes(), args.patch.read_bytes(), args.max_bytes)
            output = args.output
        with output.open("xb") as f:
            f.write(result)
        print(f"Wrote {len(result)} bytes")
        return 0
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
