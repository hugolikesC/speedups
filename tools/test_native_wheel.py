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
    images = target.images(src)
    binaries = {image.member: files[image.member] for image in images}
    with patch.dict(os.environ, {"CC": "not-a-build-tool", "SDKROOT": "no-sdk",
                                 "ARCHFLAGS": "-arch x86_64", "CFLAGS": "-missing",
                                 "MACOSX_DEPLOYMENT_TARGET": "14.0"}):
        for image in images:
            c.require(compile_extension(src, image) == binaries[image.member],
                      "environment affected build of " + image.filename)

    key = src.info + "RECORD"
    copy = folder / pure.name
    sources = ["speedups/" + image.source for image in images]
    if src.has_rank:
        sources.append("speedups/order.py")
    if src.has_columns:
        sources.extend(("speedups/columns.py", "speedups/accelerator.py"))
    c.require(len(images) == 1 + src.has_rank + src.has_columns, "missing release image")
    for name in sources:
        incomplete = dict(src.files)
        del incomplete[name]
        copy.write_bytes(archive(incomplete, key))
        reject(lambda: c.portable(copy), "missing portable source " + name)
        copy.write_bytes(archive({**src.files, name: src.files[name] + b" "}, key))
        reject(lambda: c.portable(copy), "changed source with recomputed RECORD " + name)
        changed = archive({**files, name: files[name] + b" "}, key)
        reject(lambda: c.verify(src, target, changed), "changed native source " + name)
    for name in [*sources, *binaries]:
        records = {**files, name: files[name] + b" "}
        reject(lambda: c.verify_record(records, key), "checksum mismatch " + name)
        missing = dict(files)
        del missing[name]
        bad = archive(missing, key)
        reject(lambda: c.verify(src, target, bad), "missing file " + name)
    for name, value in (("speedups/other.so", files[target.member]), ("../file.py", b""),
                        (src.info+"METADATA", b"changed")):
        bad = archive({**files, name: value}, key)
        reject(lambda: c.verify(src, target, bad), name)
    for key1, value in ((b"false", b"true"), (target.tag.encode(), b"py3-none-any")):
        path = src.info+"WHEEL"
        changed = files[path].replace(key1, value)
        c.require(changed != files[path], "expected metadata field")
        bad = archive({**files, path: changed}, key)
        reject(lambda: c.verify(src, target, bad), "wrong tag or pure flag")

    for index, image in enumerate(images):
        missing = dict(binaries)
        del missing[image.member]
        reject(lambda: c.pack(src, target, missing), "missing extension " + image.filename)
        for other in images[index + 1:]:
            swapped = {**binaries, image.member: binaries[other.member], other.member: binaries[image.member]}
            bad = c.pack(src, target, swapped)
            reject(lambda: c.verify(src, target, bad), "swapped " + image.module + " and " + other.module)
        for other in images:
            if image != other:
                substituted = {**binaries, image.member: files[other.member]}
                bad = c.pack(src, target, substituted)
                reject(lambda: c.verify(src, target, bad), "substituted image " + image.filename)
        invalid_images(src, target, binaries, image)


def invalid_images(src, target, binaries, image):
    # Rewrite one binary, then rebuild every wheel checksum. Only static checks
    # and the platform signature validator see these deliberately invalid files.
    binary = binaries[image.member]

    def reject_image(data, reason):
        altered = c.pack(src, target, {**binaries, image.member: data})
        reject(lambda: c.verify(src, target, altered), image.filename + " " + reason)

    changes = [(4, 0x01000007, "x86_64"), (12, 6, "dynamic library"),
               (offset(binary, 0x32) + 8, 2, "non-macOS platform"),
               (offset(binary, 0x32) + 12, 12 << 16, "wrong deployment target"),
               (offset(binary, 0x1B), 0x8000001C, "runtime search path"),
               (offset(binary, 0x1D) + 12, 0, "empty signature")]
    for position, value, reason in changes:
        raw = bytearray(binary)
        pack_into("<I", raw, position, value)
        reject_image(bytes(raw), reason)
    changed = binary.replace(c.LIBSYSTEM, b"@" + c.LIBSYSTEM[1:])
    reject_image(changed, "unexpected dependency")
    raw = bytearray(binary)
    raw[4096] ^= 1
    reject_image(bytes(raw), "altered signed page")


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
