"""Byte-preserving record slices over regular files, with an optional sparse index."""
from array import array
from bisect import bisect_left
import ctypes as c
import operator
import os
from pathlib import Path
import shlex
import stat
import subprocess
import sys

PAGE = 4096
WINDOW = 1 << 20


class FileChanged(OSError):
    """Index identity, file size or content timestamps changed during use."""


def build(directory, *, portable=False):
    """Compile the optional native kernel in an existing directory."""
    def flags(key, default=""):
        return shlex.split(os.getenv(key, default))
    mac = sys.platform == "darwin"
    filename = "byte-scan" + ("-portable" if portable else "")
    dst = Path(directory).resolve() / (filename + (".dylib" if mac else ".so"))
    cpp = flags("CPPFLAGS")
    if mac and "SDKROOT" not in os.environ and "-isysroot" not in cpp:
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        cpp.extend(["-isysroot", sdk])
    cmd = (flags("CC", "cc") + cpp
           + flags("CFLAGS", "-std=c11 -O3 -Wall -Wextra")
           + ["-fPIC", "-dynamiclib" if mac else "-shared"]
           + (["-DBS_PORTABLE"] if portable else [])
           + [str(Path(__file__).with_name("scan_core.c"))]
           + flags("LDFLAGS") + ["-o", str(dst)])
    subprocess.run(cmd, check=True)
    return dst


class Native:
    """Optional accelerator for one-byte delimiters. Load a trusted local build."""
    def __init__(self, path):
        if array("Q").itemsize != 8:
            raise RuntimeError("expected 64-bit Q entries")
        dll = self.dll = c.CDLL(str(Path(path).resolve()))
        size, byte, addr, u64 = c.c_size_t, c.c_ubyte, c.c_void_p, c.c_uint64
        dll.bs_backend.argtypes, dll.bs_backend.restype = [], c.c_char_p
        self.name = dll.bs_backend().decode("ascii")
        dll.bs_count.argtypes, dll.bs_count.restype = [c.c_char_p, size, byte], size
        dll.bs_pages.argtypes = [c.c_char_p, size, size, byte, u64, addr]
        dll.bs_pages.restype = u64
        dll.bs_select.argtypes = [c.c_char_p, size, size, byte, size]
        dll.bs_select.restype = size
        dll.bs_dense.argtypes = [c.c_char_p, size, byte, u64, addr, size]
        dll.bs_dense.restype = size

    def _count(self, data, delim):
        return self.dll.bs_count(data, len(data), delim[0])

    def _select(self, data, delim, left, rank):
        offset = self.dll.bs_select(data, len(data), left, delim[0], rank)
        if not offset:
            raise FileChanged("expected delimiter has disappeared")
        return left+offset

    def _pages(self, data, width, delim, prior, result, pos):
        slots = (len(data)+width-1)//width
        if pos < 0 or pos + slots > len(result):
            raise ValueError("insufficient page storage")
        return self.dll.bs_pages(data, len(data), width, delim[0], prior,
                                 result.buffer_info()[0]+8*pos)

    def _dense(self, data, delim, base):
        n = self._count(data, delim)
        result = array("Q", [0])*n
        wrote = self.dll.bs_dense(data, len(data), delim[0], base, result.buffer_info()[0], n)
        if wrote != n:
            raise RuntimeError("inconsistent dense index")
        return result


def _identity(file):
    s = os.fstat(file.fileno())
    if not stat.S_ISREG(s.st_mode):
        raise ValueError("a regular file is required")
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _stable(file, identity):
    if _identity(file) != identity:
        raise FileChanged("file changed, rebuild the index")


def _read(file, start, length):
    if length <= 0:
        return b""
    data = os.pread(file.fileno(), length, start)
    if len(data) == length:
        return data
    parts = [data]
    done = len(data)
    while done < length:
        more = os.pread(file.fileno(), min(WINDOW, length-done), start+done)
        if not more:
            raise FileChanged("unexpected end of file")
        parts.append(more)
        done += len(more)
    return b"".join(parts)


def _options(delimiter, width):
    if not isinstance(delimiter, bytes) or not delimiter:
        raise ValueError("delimiter must be a nonempty bytes object")
    width = operator.index(width)
    if width < 1 or width > sys.maxsize:
        raise ValueError("invalid scan width")
    return max(width, len(delimiter))


def _slices(ranges):
    for bounds in ranges:
        if isinstance(bounds, slice):
            if bounds.step is not None and operator.index(bounds.step) != 1:
                raise ValueError("only contiguous slices are supported")
            a, b = bounds.start, bounds.stop
        else:
            a, b = bounds
        yield (0 if a is None else operator.index(a),
               None if b is None else operator.index(b))


def _select(data, delim, left, rank, kernel):
    """Offset after the rank-th non-overlapping match at or beyond left."""
    if rank > 4 and kernel and len(delim) == 1:
        return kernel._select(data, delim, left, rank)
    if rank > 32 and len(delim) == 1:
        # Visit large ranges only once. Only refine the last 8 KiB.
        hi = len(data)
        while hi-left > 8192:
            end = left+8192
            hits = data.count(delim,left,end)
            if hits >= rank:
                hi = end
                break
            left, rank = end, rank-hits
        while hi-left > 256 and rank > 4:
            mid = (left+hi)//2
            hits = data.count(delim,left,mid)
            if hits >= rank:
                hi = mid
            else:
                left, rank = mid, rank-hits
        if rank > 24:
            return hi-len(data[left:hi].split(delim,rank)[-1])
    elif rank > 32:
        # The count in a prefix is monotone, even for overlapping patterns.
        lo, hi = left, len(data)
        while lo+1 < hi:
            mid = (lo+hi)//2
            if data.count(delim, left, mid) < rank:
                lo = mid
            else:
                hi = mid
        return hi
    for _ in range(rank):
        at = data.find(delim, left)
        if at == -1:
            raise FileChanged("expected delimiter has disappeared")
        left = at+len(delim)
    return left


def _resolve_page(data, delim, until, offsets, page_start, skip, previous, kernel):
    cursor = skip
    for target, key in until:
        cursor = _select(data, delim, cursor, target-previous, kernel)
        offsets[key] = page_start+cursor
        previous = target


def _bounds(queries, offsets):
    out = []
    for a,b in queries:
        begin = offsets[a]
        out.append((begin, max(begin, offsets[b])))
    return out


def _fetch(file, positions):
    return [_read(file, a, b-a) for a,b in positions]


class Index:
    """Reusable packed page counts for an open, unchanged regular file."""
    def __init__(self, path, delimiter=b"\n", *, page=PAGE, kernel=None):
        self.page = _options(delimiter, page)
        self.delimiter = delimiter
        self.kernel = kernel if len(delimiter) == 1 else None
        self.file = open(path, "rb", buffering=0)
        try:
            self.identity = _identity(self.file)
            self.size = self.identity[2]
            pages = (self.size+self.page-1)//self.page
            self.ends = array("Q", [0])*pages
            self.skips = array("Q")
            terminated = self._single() if len(delimiter) == 1 else self._multi()
            self.records = (self.ends[-1] if pages else 0) + int(self.size > 0 and not terminated)
            _stable(self.file, self.identity)
        except BaseException:
            self.file.close()
            raise

    def _single(self):
        width = self.page
        chunk = width*max(1, WINDOW//width)
        total = 0
        data = b""
        for start in range(0, self.size, chunk):
            data = _read(self.file, start, min(chunk, self.size-start))
            page = start//width
            if self.kernel:
                total = self.kernel._pages(data, width, self.delimiter, total, self.ends, page)
            else:
                for j in range(0, len(data), width):
                    total += data.count(self.delimiter, j, j+width)
                    self.ends[page] = total
                    page += 1
        return data.endswith(self.delimiter)

    def _multi(self):
        width, d = self.page, self.delimiter
        skip = total = 0
        terminated = False
        for i, start in enumerate(range(0, self.size, width)):
            self.skips.append(skip)
            # Assign each match to the page in which its first byte falls.
            n = min(self.size-start, width+len(d)-1)
            data = _read(self.file, start, n)
            hits = data.count(d, skip)
            total += hits
            self.ends[i] = total
            if hits and start+n == self.size and data.endswith(d):
                terminated = data.count(d, skip, n-1) < hits
            if (hits and n > width and data.find(d, max(skip, width-len(d)+1)) >= 0
                    and data.count(d, skip, width) < hits):
                # Only one match can straddle the page boundary. A raw
                # rfind would choose the wrong match for overlapping tokens.
                skip = _select(data, d, skip, hits, None) - width
            else:
                skip = 0
        return terminated

    @property
    def index_bytes(self):
        return sum(a.itemsize*len(a) for a in (self.ends, self.skips))

    def __enter__(self):
        return self

    def close(self):
        self.file.close()

    def __exit__(self, *_):
        self.close()

    def __len__(self):
        return self.records

    def _norm(self, i):
        if i is None:
            return self.records
        if i < 0:
            return max(0, self.records+i)
        return min(i, self.records)

    def bounds(self, ranges):
        """Return byte offsets [begin, end) in the caller's order."""
        _stable(self.file, self.identity)
        queries = [(self._norm(a), self._norm(b)) for a,b in _slices(ranges)]
        targets = sorted({r for pair in queries for r in pair if 0 < r < self.records})
        offsets = {0: 0, self.records: self.size}
        i = 0
        while i < len(targets):
            page = bisect_left(self.ends, targets[i])
            if page == len(self.ends):
                raise FileChanged("missing delimiter page")
            prev = self.ends[page-1] if page else 0
            start = page*self.page
            n = min(self.size-start, self.page+len(self.delimiter)-1)
            data = _read(self.file, start, n)
            skip = self.skips[page] if self.skips else 0
            j = i+1
            while j < len(targets) and targets[j] <= self.ends[page]:
                j += 1
            _resolve_page(data, self.delimiter, ((t,t) for t in targets[i:j]),
                          offsets, start, skip, prev, self.kernel)
            i = j
        _stable(self.file, self.identity)
        return _bounds(queries, offsets)

    def read(self, ranges):
        out = _fetch(self.file, self.bounds(ranges))
        _stable(self.file, self.identity)
        return out

    def __getitem__(self, key):
        if isinstance(key, slice):
            return self.read([key])[0]
        i = operator.index(key)
        if i < 0:
            i += self.records
        if not 0 <= i < self.records:
            raise IndexError("no such record")
        return self.read([(i,i+1)])[0]

    def copy(self, bounds, sink, *, chunk=WINDOW):
        """Stream one slice to a binary sink. A failed copy can leave partial output."""
        chunk = _options(b"\n", chunk)
        [(a, b)] = self.bounds([bounds])
        for pos in range(a,b,chunk):
            buf = memoryview(_read(self.file, pos, min(chunk,b-pos)))
            while buf:
                n = sink.write(buf)
                if not n or n < 0 or n > len(buf):
                    raise OSError("short write")
                buf = buf[n:]
        _stable(self.file, self.identity)
        return b-a


def _direction(file, size, delim, targets, backwards, offsets, window, kernel):
    """Resolve sorted ranks from one edge without building an index."""
    if not targets:
        return
    pos = size if backwards else 0
    index = total = 0
    width = min(window, 8192)
    while index < len(targets):
        n = min(width, pos if backwards else size-pos)
        if not n:
            break
        start = pos-n if backwards else pos
        data = _read(file, start, n)
        hits = kernel._count(data, delim) if kernel else data.count(delim)
        end = index
        while end < len(targets) and targets[end][0] <= total+hits:
            end += 1
        if end > index:
            local = targets[index:end]
            if backwards:
                local = [(total+hits-r+1,k) for r,k in reversed(local)]
                prev = 0
            else:
                prev = total
            _resolve_page(data, delim, local, offsets, start, 0, prev, kernel)
            index = end
        total += hits
        pos += -n if backwards else n
        width = min(window, 2*width)
    for _,key in targets[index:]:
        offsets[key] = 0 if backwards else size


def read_ranges(path, ranges, delimiter=b"\n", *, window=WINDOW, kernel=None):
    """Read a batch of contiguous slices without retaining a file index."""
    window = _options(delimiter, window)
    queries = list(_slices(ranges))
    if len(delimiter) != 1:
        with Index(path, delimiter, page=min(window,PAGE)) as index:
            return index.read(queries)
    with open(path, "rb", buffering=0) as file:
        identity = _identity(file)
        size = identity[2]
        offsets = {None: size, 0: 0}
        keys = sorted({k for q in queries for k in q if k is not None})
        pos = [(k,k) for k in keys if k > 0]
        _direction(file,size,delimiter,pos,False,offsets,window,kernel)
        if keys and keys[0] < 0:
            terminal = int(size > 0 and _read(file,size-1,1) == delimiter)
            neg = [(-k+terminal,k) for k in reversed(keys) if k < 0]
            _direction(file,size,delimiter,neg,True,offsets,window,kernel)
        out = _fetch(file, _bounds(queries, offsets))
        _stable(file, identity)
        return out


def tail(path, count, delimiter=b"\n", *, window=WINDOW, kernel=None):
    """Return the final count records, reusing blocks read from the end."""
    count = operator.index(count)
    if count < 0:
        raise ValueError("tail count must be nonnegative")
    window = _options(delimiter,window)
    if not count:
        with open(path,"rb",buffering=0) as file:
            _identity(file)
        return b""
    if len(delimiter) != 1:
        with Index(path,delimiter,page=min(window,PAGE)) as ix:
            return ix[-count:]
    with open(path,"rb",buffering=0) as file:
        identity = _identity(file)
        pos = identity[2]
        need = count
        chunks = []
        width = min(window, 32768)
        while pos:
            n = min(width,pos)
            pos -= n
            data = _read(file,pos,n)
            if not chunks:
                need += int(data.endswith(delimiter))
            if not kernel and need <= 256 and n <= 65536:
                parts = data.rsplit(delimiter,need)
                hits = len(parts)-1
                cut = len(parts[0])+1
            else:
                hits = kernel._count(data,delimiter) if kernel else data.count(delimiter)
                if hits >= need:
                    cut = _select(data,delimiter,0,hits-need+1,kernel)
            if hits >= need:
                chunks.append(data[cut:])
                break
            chunks.append(data)
            need -= hits
            width = min(window,width*2)
        _stable(file,identity)
        return b"".join(reversed(chunks))


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    q = p.add_mutually_exclusive_group(required=True)
    q.add_argument("--tail", type=int, help="final N records")
    q.add_argument("--slice", action="append", nargs=2, metavar=("START","STOP"),
                   help="zero-based half-open record range, use 'end' for the stop at EOF")
    p.add_argument("--delimiter-hex", type=bytes.fromhex, default=b"\n",
                   help="nonempty hexadecimal bytes, default 0a")
    p.add_argument("--library", type=Path, help="trusted local scan_core build")
    p.add_argument("--indexed", action="store_true",
                   help="build a sparse index and stream the selected bytes")
    p.add_argument("--page", type=int, default=PAGE, help="index page size")
    args = p.parse_args()
    try:
        kernel = Native(args.library) if args.library else None
        sink = sys.stdout.buffer
        if args.tail is None:
            ranges = [(int(a),None if b == "end" else int(b)) for a,b in args.slice]
        elif args.tail < 0:
            p.error("--tail cannot be negative")
        else:
            ranges = [(-args.tail,None) if args.tail else (0,0)]
        if args.indexed:
            with Index(args.path,args.delimiter_hex,page=args.page,kernel=kernel) as ix:
                for bounds in ranges:
                    ix.copy(bounds,sink)
        elif args.tail is not None:
            sink.write(tail(args.path,args.tail,args.delimiter_hex,kernel=kernel))
        else:
            for output in read_ranges(args.path,ranges,args.delimiter_hex,kernel=kernel):
                sink.write(output)
        sink.flush()
    except (ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
