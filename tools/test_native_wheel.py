"""Negative controls for the optional arm64 wheel tools. Never run modified native code."""
import argparse
from io import BytesIO
import os
from pathlib import Path
from struct import pack_into, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_native_wheel import compile_extension
import check_native_wheel as c


def reject(callback, message):
    try:
        callback()
    except (ValueError, subprocess.CalledProcessError):
        return
    raise AssertionError("accepted " + message)


def archive(files, record):
    data = dict(files)
    data[record] = c.record(data, record, sorted(set(data) - {record}))
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, payload in data.items():
            z.writestr(name, payload)
    return buf.getvalue()


def offset(data, wanted):
    at = 32
    for _ in range(unpack_from("<I", data, 16)[0]):
        cmd, length = unpack_from("<II", data, at)
        if cmd == wanted:
            return at
        at += length
    raise AssertionError("missing required command")


def negative(pure, native, folder):
    target, src = c.host(), c.portable(pure)
    c.require(native.name == src.wheel(target.tag), "expected wheel for this interpreter")
    files = c.verify(src, target, native.read_bytes())
    binary = files[target.member]
    with patch.dict(os.environ, {"CC": "not-a-build-tool", "SDKROOT": "no-sdk",
                                 "ARCHFLAGS": "-arch x86_64", "CFLAGS": "-missing",
                                 "MACOSX_DEPLOYMENT_TARGET": "14.0"}):
        c.require(compile_extension(src, target) == binary, "environment affected build")

    key = src.info + "RECORD"
    altered = {**src.files, "speedups/fused.c": b"/* Changed source */\n"}
    copy = folder / pure.name
    copy.write_bytes(archive(altered, key))
    reject(lambda: c.portable(copy), "changed source with recomputed RECORD")
    records = dict(files)
    records["speedups/fused.c"] += b" "
    reject(lambda: c.verify_record(records, key), "checksum mismatch")
    for name, value in (("speedups/other.so", binary), ("../file.py", b""),
                        ("speedups/fused.c", b" "), (src.info+"METADATA", b"changed")):
        bad = archive({**files, name: value}, key)
        reject(lambda: c.verify(src, target, bad), name)
    for key1, value in ((b"false", b"true"), (target.tag.encode(), b"py3-none-any")):
        path = src.info+"WHEEL"
        changed = files[path].replace(key1, value)
        c.require(changed != files[path], "expected metadata field")
        bad = archive({**files, path: changed}, key)
        reject(lambda: c.verify(src, target, bad), "wrong tag or pure flag")

    # Rewrite the binary, then rebuild every wheel checksum. Only static checks
    # and the platform signature validator see these deliberately invalid files.
    changes = [(4, 0x01000007, "x86_64"), (12, 6, "dynamic library"),
               (offset(binary, 0x32) + 8, 2, "non-macOS platform"),
               (offset(binary, 0x32) + 12, 12 << 16, "wrong deployment target"),
               (offset(binary, 0x1B), 0x8000001C, "runtime search path"),
               (offset(binary, 0x1D) + 12, 0, "empty signature")]
    for position, value, reason in changes:
        raw = bytearray(binary)
        pack_into("<I", raw, position, value)
        reject(lambda: c.verify(src, target, c.pack(src, target, bytes(raw))), reason)
    changed = binary.replace(c.LIBSYSTEM, b"@" + c.LIBSYSTEM[1:])
    reject(lambda: c.verify(src, target, c.pack(src, target, changed)), "unexpected dependency")
    raw = bytearray(binary)
    raw[4096] ^= 1
    reject(lambda: c.verify(src, target, c.pack(src, target, bytes(raw))), "altered signed page")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portable", type=Path)
    parser.add_argument("native", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="negative-") as stage:
        negative(args.portable, args.native, Path(stage))
    print("Verified build isolation and rejection of changed archives, metadata and native images.")


if __name__ == "__main__":
    main()
