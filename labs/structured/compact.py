"""General-purpose, reversible JSON compaction and indexed table access."""
import argparse
from contextlib import nullcontext
import sys
import zlib

if __package__:
    from . import columnpack, grouped, indexed, rowpack, treepack
    from .jsonio import dumps, loads, validate
else:
    import columnpack, grouped, indexed, rowpack, treepack
    from jsonio import dumps, loads, validate

MAGIC = {
    'rows': b'SJ1R\n',
    'columns': b'SJ1C\n',
    'tree': b'SJ1T\n',
    'indexed': indexed.MAGIC,
    'zlib': b'SJ1Z\n',
}
_BY_HEADER = {header: name for name, header in MAGIC.items()}
MODES = ('auto', 'archive', 'json', 'flat', 'rows', 'columns', 'tree', 'indexed')


def format_of(data):
    """Identify a frame header. Full validation happens during decoding."""
    if not isinstance(data, bytes):
        raise TypeError('expected frame bytes')
    if data[:1] != b'S':
        return 'json'
    if data[:5] not in _BY_HEADER:
        raise ValueError('unknown frame header')
    return _BY_HEADER[data[:5]]


def _candidates(value):
    yield 'json', dumps(value)
    if type(value) is list and all(type(r) is dict for r in value):
        if columnpack.applicable(value):
            yield 'columns', MAGIC['columns'] + dumps(columnpack.encode(value))
        yield 'rows', MAGIC['rows'] + dumps(rowpack.encode(value))
    yield 'tree', MAGIC['tree'] + dumps(treepack.encode(value))


def variants(value):
    """Return all applicable non-indexed representations before zlib."""
    validate(value)
    return dict(_candidates(value))


_PRIMITIVES = {type(None), bool, str, float, int}


def _flat(rows):
    """Skip dictionary and layout searches on a known rectangular table.

    The final JSON encoder checks UTF-8 and rejects nonfinite floats.
    Validate nested values separately to reject non-JSON Python objects.
    """
    if type(rows) is not list or (rows and type(rows[0]) is not dict):
        raise ValueError('flat mode requires an array of records')
    keys = list(rows[0]) if rows else []
    data = []
    for row in rows:
        if type(row) is not dict or list(row) != keys:
            raise ValueError('flat mode requires identical key order')
        if any(type(k) is not str for k in row):
            raise TypeError('object keys must be strings')
        cells = list(row.values())
        for cell in cells:
            if type(cell) not in _PRIMITIVES:
                validate(cell)
        data.append(cells)
    return MAGIC['rows'] + dumps(['rp1', 'd', keys, [], [], data])


def pack(value, mode='auto'):
    """Return bytes. Auto minimizes length over plain and structural formats.

    Archive also compares a zlib level-6 version of each of these frames.
    Indexed stores a directory and separate blocks for selective reading.
    A requested individual mode always uses that format.
    """
    if mode not in MODES:
        raise ValueError('unknown mode')
    if mode == 'flat':
        return _flat(value)
    validate(value)
    if mode == 'json':
        return dumps(value)
    if mode == 'indexed':
        return indexed.build(value)
    if mode in ('rows', 'columns', 'tree'):
        codec = {'rows': rowpack, 'columns': columnpack, 'tree': treepack}[mode]
        return MAGIC[mode] + dumps(codec.encode(value))
    best = None
    for _, candidate in _candidates(value):
        if best is None or len(candidate) < len(best):
            best = candidate
        if mode == 'archive' and len(best) > len(MAGIC['zlib']):
            compressed = MAGIC['zlib'] + zlib.compress(candidate, 6)
            if len(compressed) < len(best):
                best = compressed
    return best


def unpack(data):
    """Read a single trusted frame into fresh JSON values."""
    name = format_of(data)
    if name == 'zlib':
        data = indexed.inflate(data[5:])
        name = format_of(data)
        if name in ('zlib', 'indexed'):
            raise ValueError('invalid archive member')
    if name == 'json':
        return loads(data)
    if name == 'indexed':
        return list(indexed.IndexedTable(data).records())
    codec = {'rows': rowpack, 'columns': columnpack, 'tree': treepack}[name]
    return codec.decode(loads(data[5:]))


def _parser():
    ap = argparse.ArgumentParser(description=__doc__)
    commands = ap.add_subparsers(dest='cmd', required=True)
    for name, help_text in (
        ('pack', 'read a JSON value and write a frame'),
        ('unpack', 'read a frame and write compact JSON'),
        ('project', 'read selected fields of an indexed table'),
        ('row', 'read one zero-based row of an indexed table'),
        ('sum-int', 'sum an integer field of an indexed table'),
        ('sum-by', 'sum an integer metric grouped by a string field'),
        ('count', 'count the exact matches of a JSON value in an indexed field'),
    ):
        p = commands.add_parser(name, help=help_text)
        p.add_argument('-i', '--input', help='read this file instead of standard input')
        if name == 'pack':
            p.add_argument('--mode', choices=MODES, default='auto')
        elif name == 'project':
            p.add_argument('keys', nargs='+')
        elif name == 'row':
            p.add_argument('index', type=int)
            p.add_argument('keys', nargs='*')
        elif name == 'sum-by':
            p.add_argument('key')
            p.add_argument('metric')
        elif name in ('sum-int', 'count'):
            p.add_argument('key')
            if name == 'count':
                p.add_argument('value', help='JSON literal, including quotes for a string')
    return ap


def _run(args, source):
    if args.cmd == 'pack':
        return pack(loads(source.read()), args.mode)
    if args.cmd == 'unpack':
        return dumps(unpack(source.read()))
    # A seekable file supports selective I/O. A pipe has to be buffered.
    table = indexed.IndexedTable(source if source.seekable() else source.read())
    if args.cmd == 'project':
        value = list(table.records(args.keys))
    elif args.cmd == 'row':
        value = table.row(args.index, args.keys or None)
    elif args.cmd == 'sum-int':
        value = table[args.key].sum_int()
    elif args.cmd == 'sum-by':
        value = grouped.sum_by(table, args.key, args.metric)
    else:
        value = table[args.key].count(loads(args.value))
    return dumps(value)


def main(argv=None):
    ap = _parser()
    args = ap.parse_args(argv)
    try:
        with (open(args.input, 'rb') if args.input else nullcontext(sys.stdin.buffer)) as src:
            result = _run(args, src)
    except (ValueError, TypeError, KeyError, IndexError, OSError) as err:
        ap.error(str(err))
    # No newline. Binary frames are length-sensitive.
    sys.stdout.buffer.write(result)


if __name__ == '__main__':
    main()
