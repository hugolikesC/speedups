"""Compress byte records and inspect or search the resulting archive locally."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import sys

if __package__:
    from . import frontcode, phrases, prefix, histogram
    from .matcher import Matcher
    from ._byte_inputs import exact_bytes
else:
    import frontcode
    import histogram
    import phrases
    import prefix
    from matcher import Matcher
    from _byte_inputs import exact_bytes

CODECS = {"front": frontcode, "prefix": prefix, "phrases": phrases, "shared": phrases}
LIMIT = 64 << 20


def decode(blob):
    blob = exact_bytes(blob)
    magic = blob[:4]
    if magic == b"PFX1":
        return prefix.Archive(blob)
    if magic == b"SGR1":
        return phrases.Archive(blob)
    return frontcode.Archive(blob)


def split(data, records):
    """Choose record boundaries. Concatenating those records recovers data."""
    if type(data) is not bytes and issubclass(type(data), bytes):
        data = exact_bytes(data)
    if records == "lines":
        return data.splitlines(keepends=True)
    if records == "file":
        return [data]
    size = int(records)
    if size <= 0:
        raise ValueError("record size must be positive")
    return [data[i:i + size] for i in range(0, len(data), size)]


def pack(records, codec="front", width=None, reverse=False):
    if reverse:
        if codec != "front" or width is not None:
            raise ValueError("--reverse requires --codec front without --width")
        return frontcode.encode(records, reverse=True)
    if codec != "phrases" and width is not None:
        raise ValueError("--width requires --codec phrases")
    if codec == "phrases":
        return phrases.encode(records, width=width)
    if codec == "shared":
        return phrases.encode_shared(records)
    return CODECS[codec].encode(records)


@contextmanager
def destination(name):
    if name == "-":
        yield sys.stdout.buffer
        return
    path = Path(name)
    stream = path.open("xb")
    try:
        with stream:
            yield stream
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def extract(archive, stream, limit, record=None):
    """Respect the aggregate byte limit, even with nested highly repeated phrases."""
    if limit < 0:
        raise ValueError("max-output cannot be negative")
    if record is None:
        total = getattr(archive, "raw_bytes", None)
    else:
        total = archive.length(record)
    if total is not None and total > limit:
        raise ValueError("expanded size exceeds --max-output")
    if isinstance(archive, frontcode.Archive):
        ids = range(len(archive)) if record is None else (record,)
        for i in ids:
            limit -= archive.length(i)
            if limit < 0:
                raise ValueError("expanded size exceeds --max-output")
            stream.write(archive[i])
    elif isinstance(archive, phrases.Archive) and total > archive.max_materialize:
        chunk = min(1 << 20, archive.max_materialize)
        if not chunk:
            raise ValueError("nonempty record with zero materialization limit")
        ids = range(len(archive)) if record is None else (record,)
        for i in ids:
            for j in range(0, archive.length(i), chunk):
                stream.write(archive.part(i, j, j + chunk))
    else:
        rows = archive if record is None else (archive[record],)
        for row in rows:
            limit -= len(row)
            if limit < 0:
                raise ValueError("expanded size exceeds --max-output")
            stream.write(row)


def count(archive, patterns):
    matcher = Matcher(patterns)
    if isinstance(archive, frontcode.Archive):
        return sum(map(matcher.count, archive))
    return archive.count(matcher)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(required=True, dest="command")
    enc = commands.add_parser("pack", help="compress a byte stream")
    enc.add_argument("source")
    enc.add_argument("output")
    enc.add_argument("--records", default="lines", metavar="lines|file|N",
                     help="records are lines with endings, one whole file, or N-byte blocks")
    enc.add_argument("--codec", choices=tuple(CODECS), default="front")
    enc.add_argument("--reverse", action="store_true", help="share suffixes in the front codec")
    enc.add_argument("--width", type=int, help="fixed phrase width in bytes (default uses lines)")
    dec = commands.add_parser("unpack", help="restore the stream or one zero-based record")
    dec.add_argument("source")
    dec.add_argument("output")
    dec.add_argument("--record", type=int)
    dec.add_argument("--max-output", type=int, default=LIMIT, help="byte cap, default 64 MiB")
    info = commands.add_parser("info", help="print archive metadata")
    info.add_argument("source")
    search = commands.add_parser("count", help="count overlapping matches inside records")
    search.add_argument("source")
    search.add_argument("patterns", nargs="+")
    search.add_argument("--by-pattern", action="store_true", help="print a JSON count per pattern ID")
    search.add_argument("--hex", action="store_true", help="interpret all patterns as hex bytes")
    args = cli.parse_args(argv)
    try:
        data = sys.stdin.buffer.read() if args.source == "-" else Path(args.source).read_bytes()
        if args.command == "pack":
            blob = pack(split(data, args.records), args.codec, args.width, args.reverse)
            with destination(args.output) as out:
                out.write(blob)
            return
        archive = decode(data)
        if args.command == "unpack":
            with destination(args.output) as out:
                extract(archive, out, args.max_output, args.record)
        elif args.command == "info":
            fields = dict(format=data[:4].decode("ascii"), records=len(archive),
                          stored_bytes=len(data))
            for field in ("raw_bytes", "nodes", "edge_bytes", "literal_bytes"):
                if hasattr(archive, field):
                    fields[field] = getattr(archive, field)
            print(json.dumps(fields))
        else:
            words = [bytes.fromhex(p) if args.hex else p.encode() for p in args.patterns]
            if args.by_pattern:
                print(json.dumps(histogram.counts(archive, Matcher(words))))
            else:
                print(count(archive, words))
    except (ValueError, OSError, IndexError, OverflowError, MemoryError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
