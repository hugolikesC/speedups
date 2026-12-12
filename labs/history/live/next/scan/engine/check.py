"""Build both scan variants in temporary storage and check the complete worker."""
from hashlib import sha1
import io
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from native import Native, Scanner, NEXT


def equal(got, want):
    if got != want:
        raise AssertionError((got, want))


def compile_scan(directory, portable):
    cc = shlex.split(os.environ.get("CC", "cc"))
    name = "portable" if portable else "default"
    flag, suffix = ("-dynamiclib", ".dylib") if sys.platform == "darwin" else ("-shared", ".so")
    library = directory / (name + suffix)
    flags = ["-DSCAN_PORTABLE"] if portable else []
    subprocess.run([*cc, "-O3", "-std=c11", "-fPIC", flag, *flags, HERE.parent / "scan.c",
                    "-o", library], cwd=directory, check=True, timeout=60)
    return library


def counts(data):
    return [len(data), data.count(b"\n") + int(bool(data) and not data.endswith(b"\n")),
            data.count(b"\t")]


def packet(data):
    size = str(len(data)).encode("ascii")
    oid = sha1(b"blob " + size + b"\0" + data, usedforsecurity=False).hexdigest().encode("ascii")
    return oid, oid + b" blob " + size + b"\n" + data + b"\n"


class Short(io.BytesIO):
    def readinto(self, buf):
        return super().readinto(memoryview(buf)[:9123])


def packets(root, scanner):
    calls = []

    class Observed:
        def count(self, buf, n):
            equal(type(buf), bytearray)
            equal(len(buf), 65536)
            calls.append(n)
            return scanner.count(buf, n)

    reader = Native(root, Observed())
    for data, source, expected in (
        (b"", io.BytesIO, []),
        (b"\n\t\x00\xff\r", io.BytesIO, []),
        (b"\t" * 8191, io.BytesIO, []),
        (b"\n" * 8192, io.BytesIO, [8192]),
        (b"\t" * 8193, io.BytesIO, [8193]),
        (b"\t\n" * 32768, io.BytesIO, [65536]),
        (b"\t\n" * 65536 + b"x", io.BytesIO, [65536, 65536]),
        (b"\n" * 65536 + b"\0" * 8191, io.BytesIO, [65536]),
        (b"\t" * 65536 + b"\n" * 8192, io.BytesIO, [65536, 8192]),
        (bytes(range(256)) * 300, Short, [9123] * 8),
    ):
        calls.clear()
        oid, raw = packet(data)
        source = source(raw + b"next")
        equal(reader._count(source, oid), counts(data))
        equal(source.read(), b"next")
        equal(calls, expected)

    for data in (b"x\t", b"x" * 65536 + b"\n\t"):
        oid, raw = packet(data)
        for invalid in (
            oid + b" missing\n", b"0" * 40 + raw[40:],
            raw.replace(b" blob ", b" tree ", 1), raw.replace(b" blob ", b" blob 0", 1),
            oid + b" blob " + str(sys.maxsize + 1).encode("ascii") + b"\n",
            raw[:-2], raw[:-1], raw[:-1] + b"!", raw[:-2] + b"x\n",
        ):
            try:
                reader._count(io.BytesIO(invalid), oid)
            except ValueError:
                continue
            raise AssertionError("malformed or corrupt blob accepted")


def fixture(repo):
    repo.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CEILING_DIRECTORIES=str(repo.parent), GIT_NO_LAZY_FETCH="1")

    def git(*args, data=b""):
        cmd = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
               "-c", "protocol.allow=never", "-c", "core.fsmonitor=false", *args]
        return subprocess.run(cmd, input=data, cwd=repo, env=env, check=True,
                              stdout=subprocess.PIPE, timeout=20).stdout.strip()

    def blob(data):
        return git("hash-object", "-w", "--stdin", data=data)

    def tree(entries):
        rows = (mode + b" " + oid + b"\t" + path + b"\0" for mode, oid, path in entries)
        return git("mktree", "-z", data=b"".join(rows))

    def commit(root, message):
        who = b"Fixture <test@example.invalid> 1700000000 +0000\n"
        raw = b"tree " + root + b"\nauthor " + who + b"committer " + who + b"\n" + message + b"\n"
        return git("hash-object", "-w", "-t", "commit", "--stdin", data=raw)

    git("init", "--quiet", "--bare", "--template=", "--object-format=sha1")
    empty = commit(tree([]), b"empty")
    large = bytes(range(256)) * 512 + b"\0\t"
    strange = b"\xff\n\t.py"
    shared = blob(large)
    sub = tree([(b"100755 blob", shared, strange)])
    common = [(b"040000 tree", sub, b"src"), (b"120000 blob", blob(b"src"), b"link.py"),
              (b"100644 blob", blob(b"ignored"), b"readme")]
    first = {b"blank.py": b"", b"one.py": b"\n\r\n", b"copy.py": large, b"x.py": b"\t" * 8191,
             b"y.py": b"\n" * 8192, b"z.py": b"\n\t" * 32768 + b"\0" * 8201}
    second = {b"renamed.py": first[b"x.py"], b"z.py": b"\t" * 65536 + b"\n"}

    def snapshot(files):
        return tree(common + [(b"100644 blob", blob(data), p) for p, data in files.items()])

    a, b = snapshot(first), snapshot(second)
    first[b"src/" + strange] = second[b"src/" + strange] = large
    x, y, z = commit(a, b"first"), commit(a, b"unchanged"), commit(b, b"changed")
    return [(empty, {}), (x, first), (x, first), (y, first), (z, second), (x, first),
            (empty, {}), (z, second)]


def run_worker(path, repo, plan, data, stats=True):
    cmd = [sys.executable, "-I", "-B", "-S", path, "--repo", repo, "--job", "lines",
           "--plan", plan]
    if stats:
        cmd.append("--stats")
    result = subprocess.run(cmd, input=data, capture_output=True, check=True, timeout=30)
    return result.stdout, result.stderr


def main():
    with TemporaryDirectory() as temp:
        directory = Path(temp).resolve()
        repo = directory / "demo.git"
        snapshots = fixture(repo)
        requests = b"".join(rev + b"\n" for rev, files in snapshots)
        reference = run_worker(NEXT / "limits" / "worker.py", repo, "chunks", requests)
        rows = [[[p.hex(), counts(files[p])] for p in sorted(files)] for rev, files in snapshots]
        equal(reference[0], b"".join(json.dumps(row, separators=(",", ":")).encode("ascii") + b"\n"
                                      for row in rows))
        for portable in (False, True):
            library = compile_scan(directory, portable)
            scanner = Scanner(library)
            if portable:
                equal(scanner.backend, "portable")
            packets(repo, scanner)
            equal(run_worker(HERE / "native.py", repo, library, requests), reference)
            equal(run_worker(HERE / "native.py", repo, library, requests, False), (reference[0], b""))
            print(library.stem, scanner.backend, "passed packets, snapshots and exact work counts")


if __name__ == "__main__":
    main()
