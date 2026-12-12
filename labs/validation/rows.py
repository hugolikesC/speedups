"""Validate newline-delimited JSON from a binary file or standard input."""
import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import sys

if __package__:
    from .engine import Validator
    from .schema import decoder, natural
else:
    from engine import Validator
    from schema import decoder, natural


def lines(source, max_bytes):
    """Read LF-delimited binary records. Oversized lines yield None once."""
    natural(max_bytes, 'max_bytes')
    limit = min(max_bytes+1, sys.maxsize)
    while True:
        row = source.readline(limit)
        if not row:
            return
        if row.endswith(b'\n'):
            yield row[:-1]
        elif len(row) > max_bytes:
            # Discard the remainder in bounded chunks, keeping row numbers.
            while True:
                piece = source.readline(65536)
                if not piece or piece.endswith(b'\n'):
                    break
            yield None
        else:
            yield row


def process(validator, source, target, mode='decisions'):
    if mode not in ('decisions', 'keep', 'summary'):
        raise ValueError('unknown output mode')
    total = accepted = 0
    for row in lines(source, validator.max_bytes):
        total += 1
        valid = row is not None and validator.validate(row)
        accepted += int(valid)
        if mode == 'decisions':
            target.write(b'true\n' if valid else b'false\n')
        elif mode == 'keep' and valid:
            target.write(row+b'\n')
    if mode == 'summary':
        data = dict(rows=total, valid=accepted, invalid=total-accepted, reuse=validator.info())
        target.write((json.dumps(data, separators=(',', ':'))+'\n').encode('ascii'))
    return total, accepted


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('schema', type=Path)
    ap.add_argument('input', type=Path, nargs='?', help='read standard input when omitted')
    ap.add_argument('--mode', choices=['decisions', 'keep', 'summary'], default='decisions')
    ap.add_argument('--max-bytes', type=int, default=1 << 20)
    ap.add_argument('--cache-bytes', type=int, default=1 << 20)
    ap.add_argument('--max-entries', type=int, default=1024)
    ap.add_argument('--no-layout', action='store_true')
    args = ap.parse_args()
    try:
        spec = decoder().decode(args.schema.read_bytes().decode('utf-8'))
        validator = Validator(spec, max_bytes=args.max_bytes, cache_bytes=args.cache_bytes,
                              max_entries=args.max_entries, use_layout=not args.no_layout)
        source = args.input.open('rb') if args.input else nullcontext(sys.stdin.buffer)
        with source as data:
            process(validator, data, sys.stdout.buffer, args.mode)
    except (OSError, ValueError, RecursionError) as error:
        ap.error(str(error))


if __name__ == '__main__':
    main()
