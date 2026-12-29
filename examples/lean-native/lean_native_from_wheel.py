"""Run two native helpers from an exact, verified 0.21.0 release archive.

python -I -B -S lean_native_from_wheel.py WHEEL [both|stages|map]
python -I -B -S lean_native_from_wheel.py direct [both|stages|map]
python -I -B -S lean_native_from_wheel.py keys [both|stages|map]
"""
import sys

if __name__ == "__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise SystemExit("Run with Python -I -B -S.")

# Each authenticated wheel binds its size and three raw DEFLATE payloads.
# Each payload gives offset, compressed length, decoded size and decoded SHA-256.
# The portable archive is recognized for diagnostics only.
# BEGIN VERIFIED OFFSETS
RELEASE = {
    "speedups_lab-0.21.0-cp310-cp310-macosx_11_0_arm64.whl": (
        "515343ee58dd0f48af71e5ab5f9b8d0007f89a57caa542b2526bc193c92cc0e5", 181172, (
            (50, 986, 2281, "484f66adafb7e35dec2cb479e04f5c93219398f1d4655672eed9063626bdf858"),
            (84914, 2291, 7040, "6f1ce7575aad3180545de6f8c1e96edf2928810672ac3687a7a46c7e95e50037"),
            (14711, 15773, 71904, "faa3d3bfa35497e06095bc7ddd53e780fc89e9349cd41307dc06141e5eb237f5"),
        )),
    "speedups_lab-0.21.0-cp311-cp311-macosx_11_0_arm64.whl": (
        "5dbbfaa6e233b04d20b1982548680f42b40a358e6ef974607fc1c5de9024b61e", 180628, (
            (50, 986, 2281, "484f66adafb7e35dec2cb479e04f5c93219398f1d4655672eed9063626bdf858"),
            (84371, 2291, 7040, "6f1ce7575aad3180545de6f8c1e96edf2928810672ac3687a7a46c7e95e50037"),
            (14711, 15230, 71904, "d785a89abc52817429eb06f58a59acef8afe43c347d7c3f21e2b4070a5081dd3"),
        )),
    "speedups_lab-0.21.0-cp312-cp312-macosx_11_0_arm64.whl": (
        "0d7b4479a73f6262f09787c49e0e27644c5b3a94924511227c1667404d16c137", 180826, (
            (50, 986, 2281, "484f66adafb7e35dec2cb479e04f5c93219398f1d4655672eed9063626bdf858"),
            (84567, 2291, 7040, "6f1ce7575aad3180545de6f8c1e96edf2928810672ac3687a7a46c7e95e50037"),
            (14711, 15426, 71936, "b67484f4f501c6f0f939ce0dae7692b9a8be6b709a1334e176aec128e0147b32"),
        )),
    "speedups_lab-0.21.0-cp313-cp313-macosx_11_0_arm64.whl": (
        "583670f2abe81266d80e2cac27c6e6b6200644f070210766d1d34ad28d6da0d1", 180823, (
            (50, 986, 2281, "484f66adafb7e35dec2cb479e04f5c93219398f1d4655672eed9063626bdf858"),
            (84564, 2291, 7040, "6f1ce7575aad3180545de6f8c1e96edf2928810672ac3687a7a46c7e95e50037"),
            (14711, 15423, 71920, "f451483ea7bc74fb4f5ad96e367805a5ef9d8f208ec658af41e4dda0bbc11a6a"),
        )),
    "speedups_lab-0.21.0-cp314-cp314-macosx_11_0_arm64.whl": (
        "7240847be8d63c2198304f663d23f2d3a6f3d147a242bd00dcc1bb42082590e6", 180864, (
            (50, 986, 2281, "484f66adafb7e35dec2cb479e04f5c93219398f1d4655672eed9063626bdf858"),
            (84604, 2291, 7040, "6f1ce7575aad3180545de6f8c1e96edf2928810672ac3687a7a46c7e95e50037"),
            (14711, 15463, 71920, "44fc3cf4b842b97a810e9947269e91017b3c6531ed22c03dd8667412aa9526f8"),
        )),
    "speedups_lab-0.21.0-cp315-cp315-macosx_11_0_arm64.whl": (
        "3454f99cbe2f9bbd77c5fb3dc876cf68c00a76c84d9e3303a98ae0b3dd1003b5", 180867, (
            (50, 986, 2281, "484f66adafb7e35dec2cb479e04f5c93219398f1d4655672eed9063626bdf858"),
            (84607, 2291, 7040, "6f1ce7575aad3180545de6f8c1e96edf2928810672ac3687a7a46c7e95e50037"),
            (14711, 15466, 71920, "2a1553d82e85b9728c6573f0d0466d7111e7070d45f055001295fe2b903d2b3a"),
        )),
    "speedups_lab-0.21.0-py3-none-any.whl": (
        "ef7c85a3d6c196252608e3f56304a1bd568a17a106605e06528bdb75ad72550e", 165720, (
        )),
}
# END VERIFIED OFFSETS


class Refused(Exception):
    pass


def runtime():
    import _imp
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise Refused("Use a fresh interpreter with -I -B -S.")
    if (sys.implementation.name != "cpython" or not (3, 10) <= sys.version_info[:2] <= (3, 15)
            or sys.version_info.releaselevel != "final" or sys.platform != "darwin"):
        raise Refused("Requires regular arm64 CPython 3.10 through 3.15 on macOS 11 or later.")
    import posix
    host = posix.uname()
    if host.machine != "arm64" or int(host.release.split(".")[0]) < 20:
        raise Refused("Requires regular arm64 CPython 3.10 through 3.15 on macOS 11 or later.")
    tag = f"3{sys.version_info.minor}"
    # The running interpreter's own ABI and preferred loader suffix must both agree.
    if (sys.abiflags or hasattr(sys, "gettotalrefcount")
            or not getattr(sys, "_is_gil_enabled", lambda: True)()
            or sys.implementation.cache_tag != f"cpython-{tag}"
            or _imp.extension_suffixes()[:1] != [f".cpython-{tag}-darwin.so"]):
        raise Refused("Unsupported ABI, debug build or free-threaded build.")
    if any(n == "speedups" or n.startswith("speedups.") for n in sys.modules):
        raise Refused("Speedups already loaded. Start a fresh interpreter.")
    return tag


def verified(path, tag):
    """Authenticate a single bounded snapshot before using any member offsets."""
    import stat
    from hashlib import sha256
    import posix
    path = posix.fspath(path)
    if type(path) is not str:
        raise Refused("Supply the wheel as a text path.")
    name = path.rpartition("/")[2]
    if name not in RELEASE:
        raise Refused("Unknown wheel filename.")
    digest, length, entries = RELEASE[name]
    if not entries:
        raise Refused("The portable wheel has no bundled native helpers.")
    expected = f"speedups_lab-0.21.0-cp{tag}-cp{tag}-macosx_11_0_arm64.whl"
    if name != expected:
        raise Refused("This interpreter needs " + expected)
    fd = posix.open(path, posix.O_RDONLY | posix.O_NOFOLLOW | posix.O_NONBLOCK)
    with open(fd, "rb") as stream:
        if not stat.S_ISREG(posix.fstat(fd).st_mode):
            raise Refused("Expected a regular local wheel file.")
        data = stream.read(200_001)
    if len(data) != length or sha256(data).hexdigest() != digest:
        raise Refused("Wheel size or SHA-256 mismatch. Nothing loaded.")

    import zlib
    members = []
    for offset, compressed, size, pin in entries:
        decoder = zlib.decompressobj(-15)
        value = decoder.decompress(data[offset:offset+compressed], size+1)
        if (not decoder.eof or decoder.unused_data or decoder.unconsumed_tail
                or len(value) != size or sha256(value).hexdigest() != pin):
            raise Refused("Unexpected member data. Nothing loaded.")
        members.append(value)
    return members


def private_folder():
    """Ask macOS for the canonical path of the opened parent, then create a private child."""
    import fcntl
    import posix
    import stat
    if "os" in sys.modules:
        parent = sys.modules["os"].environ.get("TMPDIR") or "/tmp"
    else:
        parent = posix.environ.get(b"TMPDIR") or b"/tmp"
    if not parent.startswith("/" if type(parent) is str else b"/"):
        raise Refused("Use an absolute temporary directory.")
    fd = posix.open(parent, posix.O_RDONLY | posix.O_DIRECTORY)
    try:
        info = posix.fstat(fd)
        if (info.st_uid not in (0, posix.geteuid())
                or (info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX)):
            raise Refused("Choose a trusted private or sticky temporary directory.")
        path = fcntl.fcntl(fd, fcntl.F_GETPATH, bytes(1024)).split(b"\0", 1)[0]
        root = path.decode(sys.getfilesystemencoding(), sys.getfilesystemencodeerrors())
        if not root.startswith("/"):
            raise Refused("Cannot identify the temporary directory.")
        leaf = "speedups-" + posix.urandom(16).hex()
        posix.mkdir(leaf, 0o700, dir_fd=fd)
        return root.rstrip("/") + "/" + leaf
    finally:
        posix.close(fd)


def run_with_wheel(path, callback):
    """Pass the verified speedups.first module to one trusted callback, then clean up."""
    if not callable(callback):
        raise Refused("Supply a callable accepting speedups.first.")
    tag = runtime()
    init, first, binary = verified(path, tag)
    # CPython has already loaded these same two functions exposed by importlib.util.
    import posix
    from _frozen_importlib import module_from_spec
    from _frozen_importlib_external import spec_from_file_location
    names = ("speedups", "speedups.first", "speedups._fused")
    folder = private_folder()
    extension = folder + f"/_fused.cpython-{tag}-darwin.so"
    try:
        fd = posix.open(extension, posix.O_WRONLY | posix.O_CREAT | posix.O_EXCL | posix.O_NOFOLLOW, 0o600)
        with open(fd, "wb") as out:
            out.write(binary)
        paths = (folder + "/__init__.py", folder + "/first.py", extension)
        for name, target, source in zip(names, paths, (init, first, None)):
            spec = spec_from_file_location(name, target)
            module = module_from_spec(spec)
            sys.modules[name] = module
            if source is None:
                spec.loader.exec_module(module)
            else:
                # Python source stays in memory. Only the native loader needs a disk path.
                exec(compile(source, target, "exec", dont_inherit=True), module.__dict__)
            if "." in name:
                setattr(sys.modules["speedups"], name.split(".")[1], module)
        return callback(sys.modules["speedups.first"])
    finally:
        for name in reversed(names):
            sys.modules.pop(name, None)
        try:
            posix.unlink(extension)
            posix.rmdir(folder)
        except OSError:
            # For example, a callback may have created an extra file before raising.
            import shutil
            shutil.rmtree(folder)


def examples(jobs, method, api=None):
    from unicodedata import normalize

    def prepare(line):
        return line.partition("\t")[0]

    def finish(label):
        return " ".join(normalize("NFKC", label).casefold().split())

    results = {}
    for job in jobs:
        staged = job == "stages"
        labels = (f"  ＣＡＦＥ\u0301  Shelf   {i % 64} " for i in range(8192))
        items = tuple(f"{value}\tRecord {i}" for i, value in enumerate(labels)) if staged else tuple(labels)
        if method == "bundled":
            reply = (api.map_stages_bundled(prepare, finish, items) if staged
                     else api.map_bundled(finish, items))
        elif method == "direct":
            reply = tuple(map(finish, map(prepare, items) if staged else items))
        elif method == "keys":
            values = tuple(map(prepare, items)) if staged else items
            table = dict.fromkeys(values)
            for key in table:
                table[key] = finish(key)
            reply = tuple(map(table.__getitem__, values))
        else:
            raise Refused("Unknown method.")
        if (type(reply) is not tuple or len(reply) != 8192 or
                any(type(v) is not str or v != f"café shelf {i % 64}" for i, v in enumerate(reply))):
            raise Refused("Unexpected output.")
        results[job] = reply
    return results


def main(args):
    if args in (["--help"], ["-h"]):
        print(__doc__)
        return
    if len(args) not in (1, 2) or (len(args) == 2 and args[1] not in ("both", "map", "stages")):
        raise Refused(__doc__)
    jobs = ("stages", "map") if len(args) == 1 or args[1] == "both" else (args[1],)
    if args[0] in ("direct", "keys"):
        method = args[0]
        results = examples(jobs, method)
    else:
        method = "bundled"
        results = run_with_wheel(args[0], lambda api: examples(jobs, method, api))
    for job, result in results.items():
        print(method, job, len(result), "verified answers, first", repr(result[0]))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Refused as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit("Stopped without fallback. " + type(error).__name__) from None
