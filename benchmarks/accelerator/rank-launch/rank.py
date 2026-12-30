"""Rank a trusted TSV file, writing complete original lines to standard output.

python -IB rank.py METHOD labels|rooms LIMIT|all FILE [NATIVE_DIRECTORY]
"""

import sys


def buckets(lines, primary, secondary, limit):
    groups = {}
    for row in lines:
        groups.setdefault(primary(row), []).append(row)
    return emit(groups, secondary, limit)


def emit(groups, secondary, limit):
    out = []
    for key in sorted(groups):
        group = groups[key]
        remaining = limit - len(out)
        if len(group) == 1:
            out.append(group[0])
        elif remaining == 1:
            out.append(min(group, key=secondary))
        else:
            group.sort(key=secondary)
            out.extend(group if len(group) <= remaining else group[:remaining])
        if len(out) == limit:
            break
    return out


def label_keys(eager):
    def number(line):
        return int(line[:line.index(b"\t")])

    if eager:
        import json

        def label(line):
            return json.loads(line.split(b"\t", 2)[1].decode())[0].casefold()
    else:
        from _json import scanstring

        def label(line):
            text = line.decode()
            return scanstring(text, text.index("\t") + 3)[0].casefold()
    return number, label


def room_keys():
    import json

    def room(line):
        return line[:line.index(b"\t")]

    def demand(line):
        counts = json.loads(line.rsplit(b"\t", 1)[1].decode())
        return -(counts["confirmed"] + counts["waitlist"])

    return room, demand


def run(method, kind, limit, data, folder=None):
    if limit == 0 or not data:
        return b""
    if method == "File":
        if kind != "labels":
            raise ValueError("File supports labels only")
        if folder is not None:
            sys.path.insert(0, folder)
        import rankfile
        return rankfile.rank(data, limit)
    if kind == "labels":
        first, second = label_keys(method == "Pairs")
    elif kind == "rooms":
        first, second = room_keys()
    else:
        raise ValueError(kind)
    lines = data.splitlines(keepends=True)
    k = len(lines) if limit is None else min(len(lines), limit)
    if method in ("Pairs", "Scan"):
        if method == "Scan" and kind == "rooms":
            lines.sort(key=second)
            lines.sort(key=first)
        else:
            lines.sort(key=lambda line: (first(line), second(line)))
        del lines[k:]
        out = lines
    elif method == "Buckets":
        out = buckets(lines, first, second, k)
    elif method == "Inline":
        groups = {}
        if kind == "labels":
            for line in lines:
                groups.setdefault(int(line[:line.index(b"\t")]), []).append(line)
        else:
            for line in lines:
                groups.setdefault(line[:line.index(b"\t")], []).append(line)
        out = emit(groups, second, k)
    elif method in ("Portable", "Native"):
        if method == "Portable":
            from speedups.order import rank_once as rank
        else:
            from speedups.order import rank_bundled as rank
        out = rank(tuple(lines), first, second, limit)
    else:
        raise ValueError(method)
    return b"".join(out)


def main():
    method, kind, count, path, *folders = sys.argv[1:]
    limit = None if count == "all" else int(count)
    if limit is not None and limit < 0:
        raise ValueError("negative limit")
    if len(folders) > 1 or (folders and method != "File"):
        raise ValueError("only File accepts a module directory")
    with open(path, "rb") as stream:
        data = stream.read()
    sys.stdout.buffer.write(run(method, kind, limit, data, *folders))


if __name__ == "__main__":
    main()
