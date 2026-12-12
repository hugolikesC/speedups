"""Verify BytePair on synthetic inputs. Compilation requires --build."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from random import Random
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory

from bytepair import BytePair


HERE = Path(__file__).resolve().parent


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def rejects(error, operation, *args):
    try:
        operation(*args)
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def invalid(library):
    class Number(int):
        pass

    class Buffer(bytearray):
        def __len__(self):
            return 99999

    for bad in (True, 1.0, b"1", Number(2), None):
        rejects(TypeError, BytePair, bad, 0, library)
        rejects(TypeError, BytePair, 0, bad, library)
    for bad in (-1, 256, 2**80):
        rejects(ValueError, BytePair, bad, 0, library)
        rejects(ValueError, BytePair, 0, bad, library)
    pair = BytePair(0, 255, library)
    for bad in ("x", [0], memoryview(b"xyz"), Buffer(b"x")):
        rejects(TypeError, pair.count, bad)
    for bad in (-1, 3, 2**80):
        rejects(ValueError, pair.count, b"ab", bad)
    for bad in (True, 0.0, Number(1)):
        rejects(TypeError, pair.count, b"ab", bad)
        rejects(TypeError, pair.count_file, "unused", bad)
    for bad in (0, -1):
        rejects(ValueError, pair.count_file, "unused", bad)
    rejects(AttributeError, setattr, pair, "first", 10)
    rejects(AttributeError, setattr, pair, "second", 10)


def buffers(library):
    rng = Random(39265)
    pairs = [BytePair(a, b, library) for a, b in
             ((0, 0), (0, 255), (255, 0), (255, 255), (9, 10), (59, 59), (243, 128))]
    sizes = [0, 1, 2, 63, 64, 65, 2047, 2048, 2049, 65537, 131101]
    sizes.extend(64 * n + k for n in (255, 256, 510) for k in (-1, 0, 1, 63))
    comparisons = 0
    for size in sizes:
        for raw in (rng.randbytes(size), b"\0" * size, b"\xff" * size, b";" * size):
            work = bytearray(raw + b"\x00\xff\t\n")
            for length in {0, size // 2, size}:
                counts = Counter(raw[:length])
                for p in pairs:
                    answer = counts[p.first], counts[p.second]
                    for data in (raw, work):
                        require(p.count(data, length) == answer, (p.backend, length, answer))
                        comparisons += 1
                    if length == size:
                        require(p.count(raw) == answer == p.count(raw, None), "default length")
            require(work == raw + b"\x00\xff\t\n", "modified input")
            work.append(5)
    data = bytes(range(256)) * 10 + bytes(range(127))
    counts = Counter(data)
    for a in range(256):
        b = (a + 139) % 256
        p = BytePair(a, b, library)
        require(p.count(data) == (counts[a], counts[b]), "byte range or pair order")
        comparisons += 1
    print(f"{pairs[0].backend} passed {comparisons} prefix comparisons and input checks")


def dispatch(library):
    # Record actual native dispatches and check the input address while pinned.
    import ctypes
    data = bytearray(b"!" * 4096)
    pair = BytePair(33, 255, library)
    scan, *support = pair._native
    seen = []

    def checked(ptr, n, a, b, out):
        address = ctypes.addressof(ctypes.c_ubyte.from_buffer(data))
        require(ctypes.cast(ptr, ctypes.c_void_p).value == address, "copied input")
        rejects(BufferError, data.append, 0)
        seen.append(n)
        scan(ptr, n, a, b, out)

    pair._native = (checked, *support)
    for n in (0, 1, 2047, 2048, 2049, 4096):
        require(pair.count(data, n) == (n, 0), "threshold answer")
    require(seen == [2048, 2049, 4096], "unexpected native dispatch")
    data.clear()


def files_and_callers(library):
    counter = BytePair(13, 10, library)
    duplicate = BytePair(10, 10, library)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "binary"
        for raw in (b"", b"\r\n\0\n", b"x\r\n\xff\n" * 7011 + b"\r"):
            path.write_bytes(raw)
            truth = raw.count(13), raw.count(10)
            for n in (31, 2047, 2048, 2049, 65536):
                require(counter.count_file(path, n) == truth, "file boundary")
            require(duplicate.count_file(path) == (truth[1], truth[1]), "equal pair")

        def work(i):
            if i % 4 == 0:
                return counter.count_file(path, 4096 + i) == truth
            n = 4096 + i
            block = bytearray(b"\r" * n + b"\n" * i)
            return counter.count(block) == (n, i) and duplicate.count(block) == (i, i)

        with ThreadPoolExecutor(max_workers=4) as pool:
            require(all(pool.map(work, range(64))), "interference between callers")


def test(library):
    invalid(library)
    buffers(library)
    files_and_callers(library)
    if library is not None:
        dispatch(library)


_NATIVE = r"""
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

void scan_pair(const uint8_t *, size_t, uint8_t, uint8_t, uint64_t[2]);

static void boundaries(size_t n, size_t offset, uint8_t fill) {
    uint8_t *base = malloc(n + offset);
    if (!base) abort();
    uint8_t *data = base + offset;
    for (size_t j = 0; j < n; ++j) data[j] = fill;
    uint64_t out[2];
    scan_pair(data, n, fill, fill, out);
    if (out[0] != n || out[1] != n) abort();
    scan_pair(data, n, (uint8_t)(fill + 1), fill, out);
    if (out[0] != 0 || out[1] != n) abort();
    free(base);
}

int main(void) {
    uint8_t data[256 * 7];
    uint64_t counts[256] = {0}, out[2] = {1, 1};
    size_t n = 0;
    scan_pair(NULL, 0, 0, 255, out);
    if (out[0] || out[1]) abort();
    for (unsigned i = 0; i < 256; ++i) {
        counts[i] = i % 7 + 1;
        for (unsigned j = 0; j < counts[i]; ++j) data[n++] = (uint8_t)i;
    }
    for (unsigned a = 0; a < 256; ++a) {
        for (unsigned b = 0; b < 256; ++b) {
            scan_pair(data, n, (uint8_t)a, (uint8_t)b, out);
            if (out[0] != counts[a] || out[1] != counts[b]) abort();
        }
    }
    for (size_t offset = 0; offset < 32; ++offset) {
        for (size_t size = 1; size <= 131; ++size) boundaries(size, offset, 0);
        for (size_t size = 16318; size <= 16322; ++size) boundaries(size, offset, 255);
        boundaries(65539, offset, 147);
    }
    return 0;
}
"""


def build(folder, portable, sanitize):
    cc = shlex.split(os.environ.get("CC", "cc"))
    flags = ["-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic"]
    if portable:
        flags.append("-DSCAN_PORTABLE")
    name = "portable" if portable else "default"
    shared, suffix = ("-dynamiclib", ".dylib") if sys.platform == "darwin" else ("-shared", ".so")
    library = folder / (name + suffix)
    source = HERE / "pair.c"
    subprocess.run([*cc, *flags, "-O3", "-fPIC", shared, source, "-o", library],
                   cwd=folder, check=True)
    if portable:
        require(BytePair(0, 1, library).backend == "portable", "unexpected backend")
    test(library)
    if sanitize:
        program = folder / (name + "-checked")
        subprocess.run([*cc, *flags, "-g", "-O2", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", "-fno-omit-frame-pointer",
                        source, "-x", "c", "-", "-o", program],
                       input=_NATIVE.encode("ascii"), cwd=folder, check=True)
        subprocess.run([program], cwd=folder, check=True)
        print(f"{name} passed ASan and UBSan with all 65,536 ordered target pairs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--library", type=Path, help="test an existing trusted library")
    modes.add_argument("--build", action="store_true", help="compile in temporary storage")
    parser.add_argument("--sanitize", action="store_true")
    args = parser.parse_args()
    if args.sanitize and not args.build:
        parser.error("--sanitize requires --build")
    test(None)
    if args.library is not None:
        test(args.library)
    elif args.build:
        with TemporaryDirectory() as temp:
            for portable in (False, True):
                build(Path(temp), portable, args.sanitize)


if __name__ == "__main__":
    main()
