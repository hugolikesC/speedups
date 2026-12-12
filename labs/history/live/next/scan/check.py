"""Explicit local tests for scan.c. Compiling requires --build."""

import argparse
from array import array
import ctypes
import os
from pathlib import Path
from random import Random
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory

from scanner import Scanner

HERE = Path(__file__).resolve().parent


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def rejected(exc, function, *args):
    try:
        function(*args)
    except exc:
        return
    raise AssertionError(f"expected {exc.__name__}")


def test(counter):
    rng = Random(638109)
    comparisons = 0

    def check(value, n, raw):
        nonlocal comparisons
        expected = raw.count(10, 0, n), raw.count(9, 0, n)
        got = counter.count(value, n)
        require(got == expected, (counter.backend, n, expected, got))
        comparisons += 1

    for n in [*range(258), 1023, 1024, 1025, 8191, 8192, 8193,
              *(64 * blocks + offset for blocks in (254, 255, 256, 510, 511, 2049)
                for offset in (-1, 0, 1, 63)), 2**20 + 37]:
        for raw in (rng.randbytes(n), b"\n" * n, b"\t" * n,
                    (b"\n\t" * ((n + 1) // 2))[:n], b"\0" * n):
            check(raw, n, raw)
            workspace = bytearray(raw + b"\t\n")
            for length in (0, n // 2, n):
                check(workspace, length, raw)
            require(workspace == raw + b"\t\n", "input modified")
            workspace.append(0)  # Exposes a retained export of this buffer.

    raw = bytes(range(256)) * 130 + b"\0\n\t"
    for offset in range(64):
        storage = bytearray(b"!" * offset + raw + b"\n\t")
        with memoryview(storage)[offset:-2] as view:
            for n in (1, 63, 64, 65, 16319, 16320, 16321, len(view)):
                check(view, n, raw)
        storage.clear()
    for _ in range(250):
        data = rng.randbytes(rng.randrange(32000))
        check(data, rng.randrange(len(data) + 1), data)

    # Independent of the wrapper, verify the zero-size/null-pointer ABI.
    out = (ctypes.c_uint64 * 2)(123, 456)
    counter._scan(None, 0, out)
    require(list(out) == [0, 0], "empty native input")

    class Misleading(bytearray):
        def __len__(self):
            return 1000000

    for invalid in (None, 0, "abc", Misleading(b"x"), memoryview(b"read-only"),
                    memoryview(bytearray(12))[::2], memoryview(array("H", [1, 2])),
                    memoryview(bytearray(8)).cast("B", (4, 2))):
        rejected(TypeError, counter.count, invalid, 1)
    for length in (None, 2.0, True):
        rejected(TypeError, counter.count, b"ab", length)
    for length in (-1, 3, 2**100):
        rejected(ValueError, counter.count, bytearray(b"ab"), length)
    with TemporaryDirectory() as temp:
        path = Path(temp) / "fixture.bin"
        for data in (b"", raw, b"a\n\t\n\0" * 401):
            path.write_bytes(data)
            for block in (7, 4096, 64 * 255, 2**16):
                require(counter.count_file(path, block) == (data.count(10), data.count(9)),
                        "incorrect file totals")
        rejected(ValueError, counter.count_file, path, 0)
    print(f"{counter.backend} passed {comparisons} comparisons, bounds and file checks")


# Test exact-size allocations with deliberately shifted starts. Running an
# instrumented native executable avoids loading an ASan library into Python.
_NATIVE = r"""
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

void scan_lf_tab(const uint8_t *, size_t, uint64_t[2]);

static void test(size_t length, size_t offset, unsigned pattern) {
    uint8_t *allocation = malloc(length + offset);
    if (!allocation) abort();
    uint8_t *input = allocation + offset;
    uint64_t lf = 0, tab = 0;
    for (size_t j = 0; j < length; ++j) {
        uint8_t value = pattern ? (uint8_t)pattern : (uint8_t)(j * 67u);
        input[j] = value;
        lf += value == 10;
        tab += value == 9;
    }
    uint64_t out[2];
    scan_lf_tab(input, length, out);
    if (out[0] != lf || out[1] != tab) abort();
    free(allocation);
}

int main(void) {
    uint64_t out[2] = {1, 1};
    scan_lf_tab(NULL, 0, out);
    if (out[0] || out[1]) abort();
    for (size_t offset = 0; offset < 32; ++offset) {
        for (size_t n = 1; n <= 132; ++n) test(n, offset, 0);
        for (size_t n = 16318; n <= 16322; ++n) {
            test(n, offset, 9);
            test(n, offset, 10);
        }
        test(65537, offset, 0);
    }
    return 0;
}
"""


def build_and_test(directory, portable, sanitize):
    cc = shlex.split(os.environ.get("CC", "cc"))
    flags = ["-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic"]
    name = "portable" if portable else "default"
    if portable:
        flags.append("-DSCAN_PORTABLE")
    if sys.platform == "darwin":
        library = directory / f"{name}.dylib"
        shared = "-dynamiclib"
    else:
        library = directory / f"{name}.so"
        shared = "-shared"
    subprocess.run([*cc, *flags, "-O3", "-fPIC", shared, HERE / "scan.c", "-o", library],
                   check=True, cwd=directory)
    scanner = Scanner(library)
    if portable:
        require(scanner.backend == "portable", "failed to disable NEON")
    test(scanner)
    if sanitize:
        program = directory / (name + "-checked")
        subprocess.run([*cc, *flags, "-O2", "-g", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", "-fno-omit-frame-pointer",
                        HERE / "scan.c", "-x", "c", "-", "-o", program],
                       input=_NATIVE.encode(), cwd=directory, check=True)
        subprocess.run([program], cwd=directory, check=True)
        print(f"{name} passed AddressSanitizer and UndefinedBehaviorSanitizer")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--library", type=Path, help="test an existing trusted local library")
    modes.add_argument("--build", action="store_true", help="build both variants in temporary storage")
    parser.add_argument("--sanitize", action="store_true", help="also test ASan/UBSan executables")
    args = parser.parse_args()
    if args.library is not None:
        if args.sanitize:
            parser.error("--sanitize requires --build")
        test(Scanner(args.library))
    else:
        with TemporaryDirectory() as temp:
            for portable in (False, True):
                build_and_test(Path(temp), portable, args.sanitize)


if __name__ == "__main__":
    main()
