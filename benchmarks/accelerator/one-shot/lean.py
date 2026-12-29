"""Index a trusted, pristine Galaxy release. See LEAN.md for input constraints."""
from _json import encode_basestring as quote
import sys


def margin(text, pos):
    return (pos == 0 or text[pos-1] == "\n" or
            text[pos-1] == " " and (text.endswith(("\n ", "\n  ", "\n   "), 0, pos)
                                     or pos <= 3 and text[:pos] == " " * pos))


def next_run(text, run, start):
    pos = text.find(run, start)
    return len(text) if pos < 0 else pos


def headings(text):
    find = text.find
    sharp = find("#")
    if sharp < 0:
        return "[]"
    n = len(text)
    ticks = next_run(text, "```", 0) if "`" in text else n
    waves = next_run(text, "~~~", 0) if "~" in text else n
    rows = []
    while sharp >= 0:
        if ticks < sharp or waves < sharp:
            pos = min(ticks, waves)
            end = find("\n", pos + 3)
            if end < 0:
                break
            if margin(text, pos):
                char = text[pos]
                width = end - pos - len(text[pos:end].lstrip(char))
                fence = text[pos:pos+width]
                while True:
                    at = find(fence, end + 1)
                    if at < 0:
                        return "[" + ",".join(rows) + "]"
                    tail = at + width
                    end = find("\n", tail)
                    if end < 0:
                        return "[" + ",".join(rows) + "]"
                    if margin(text, at) and not text[tail:end].lstrip(char).strip(" \t"):
                        break
            if sharp < end:
                sharp = find("#", end + 1)
            if ticks < end:
                ticks = next_run(text, "```", end + 1)
            if waves < end:
                waves = next_run(text, "~~~", end + 1)
            continue
        end = find("\n", sharp)
        if end < 0:
            end = n
        if margin(text, sharp):
            after = sharp + 1
            while after < end and after - sharp < 6 and text[after] == "#":
                after += 1
            if after == end or text[after] in " \t":
                title = text[after+1:end].strip(" \t")
                if title and title[-1] == "#":
                    bare = title.rstrip("#")
                    if not bare or bare[-1] in " \t":
                        title = bare.rstrip(" \t")
                rows.append(f"[{after-sharp},{quote(title)}]")
        sharp = find("#", end + 1)
    return "[" + ",".join(rows) + "]"


def names(folder, prefix=""):
    from posix import scandir
    with scandir(folder) as entries:
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                yield from names(entry.path, prefix + entry.name + "/")
            elif entry.name.endswith(".md") and entry.is_file(follow_symlinks=False):
                yield prefix + entry.name, entry.path


def files(folder, home):
    items = [("Start Here.md", folder + "/Start Here.md")] if home else sorted(names(folder))
    for name, path in items:
        with open(path, "rb", buffering=0) as stream:
            yield name, stream.read().decode()


def require(ok):
    if not ok:
        raise ValueError("unsupported or invalid Galaxy ZIP")


def members(data):
    """Read the ordinary, single-disk ZIP directory. Never extract to disk."""
    from struct import unpack_from
    limit = len(data) - 22
    require(limit >= 0)
    sig, disk, start, count, total, size, pos, comment = unpack_from("<4s4H2IH", data, limit)
    require(sig == b"PK\5\6" and disk == start == comment == 0 and
            count == total < 65535 and pos + size == limit)
    seen, regions, pages = set(), [], []
    for _ in range(count):
        require(pos + 46 <= limit)
        sig, flags, method, crc, packed, plain, length, extra, note, disk, at = unpack_from(
            "<4s4xHH4xIIIHHHH6xI", data, pos)
        require(sig == b"PK\1\2" and not disk and not flags & ~0x806 and method in (0, 8))
        raw = data[pos+46:pos+46+length]
        name = raw.decode("utf8" if flags & 0x800 else "ascii")
        require(name not in seen and "\0" not in name and "\\" not in name and
                not {"", ".", ".."}.intersection(name.removesuffix("/").split("/")))
        seen.add(name)
        require(at + 30 <= limit)
        local = unpack_from("<4s2xHH4xIIIHH", data, at)
        require(local[:-1] == (b"PK\3\4", flags, method, crc, packed, plain, length))
        body = at + 30 + length + local[-1]
        require(data[at+30:at+30+length] == raw and body + packed <= limit)
        regions.append((at, body + packed))
        if name.startswith("Speedups Galaxy/") and name.endswith(".md"):
            pages.append((name.removeprefix("Speedups Galaxy/"), body, packed, method, plain, crc))
        pos += 46 + length + extra + note
    require(pos == limit)
    boundary = 0
    for start, end in sorted(regions):
        require(start >= boundary and end <= limit - size)
        boundary = end
    return sorted(pages)


def zipped(path):
    from mmap import mmap, ACCESS_READ
    from zlib import crc32, decompressobj
    with open(path, "rb", buffering=0) as stream, mmap(stream.fileno(), 0, access=ACCESS_READ) as data:
        for name, pos, packed, method, size, crc in members(data):
            body = data[pos:pos+packed]
            if method == 8:
                decoder = decompressobj(-15)
                body = decoder.decompress(body, size + 1)
                require(decoder.eof and not decoder.unused_data)
            require(len(body) == size and crc32(body) == crc)
            yield name, body.decode()


def main(task, source):
    if task in ("Folder", "Home"):
        pages = files(source, task == "Home")
    elif task == "Zip":
        pages = zipped(source)
    else:
        raise ValueError("expected Folder, Zip or Home")
    rows = (f"[{quote(path)},{headings(text)}]" for path, text in pages)
    sys.stdout.buffer.write(("[" + ",".join(rows) + "]\n").encode())


if __name__ == "__main__":
    main(*sys.argv[1:])
