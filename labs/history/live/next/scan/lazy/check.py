"""Exercise the optional native transition in isolated processes and a temporary repo."""
from hashlib import sha1
import io
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lazy import Lazy, NEXT, stream

LIMIT = 16 * 1024 * 1024
ISOLATED = [sys.executable, "-I", "-B", "-S"]


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def cold():
    touched = {"_ctypes", "ctypes", "scan.scanner", "scan.engine.native", "native"} & sys.modules.keys()
    require(not touched, f"premature imports {touched}")


def packet(data):
    size = str(len(data)).encode("ascii")
    oid = sha1(b"blob " + size + b"\0" + data, usedforsecurity=False).hexdigest().encode("ascii")
    return oid, oid + b" blob " + size + b"\n" + data + b"\n"


def malformed(reader):
    oid, raw = packet(b"X" * 8193)
    for payload in (
        oid + b" missing\n", b"0" * 40 + b" blob 16777216\n",
        oid + b" tree 16777216\n", oid + b" blob 016777216\n",
        oid + b" blob " + str(sys.maxsize + 1).encode("ascii") + b"\n",
        raw[:-2], raw[:-1], raw[:-1] + b"!", raw[:-2] + b"Y\n",
    ):
        try:
            reader._count(io.BytesIO(payload), oid)
        except ValueError:
            continue
        raise AssertionError("malformed body accepted")


def probe(repo, lib, big, empty):
    # This child starts without the eager worker or its test helpers.
    cold()
    rows = list(stream(repo, "lines", None, [big, big, empty, big]))
    require([stats["checks"] for _, stats in rows] == [1, 0, 0, 1], "plain reuse")
    cold()

    reader = Lazy(repo, lib)
    malformed(reader)
    require(reader.remaining == LIMIT, "damaged object counted")
    cold()

    oid, raw = packet(b"\t" * 8191)
    for _ in range(2050):  # More than 16 MiB, entirely below the qualifying size.
        require(reader._count(io.BytesIO(raw), oid) == [8191, 1, 8191], "tiny count")
    require(reader.remaining == LIMIT, "tiny bytes counted")
    cold()
    oid, raw = packet(b"\t\n" * 4096)
    near = Lazy(repo, lib)
    for _ in range(2046):
        near._count(io.BytesIO(raw), oid)
    for n in (16383, 8191):
        key, body = packet(b"x" * n)
        require(near._count(io.BytesIO(body), key) == [n, 1, 0], "near-boundary count")
    require(near.remaining == 1, "small blob crossed a one-byte gap")
    cold()
    near._finish(False)

    for _ in range(2047):
        require(reader._count(io.BytesIO(raw), oid) == [8192, 4096, 4096], "small count")
    cold()
    scratch = reader._scratch
    require(reader.remaining == 8192 and len(scratch) == 65536, "pre-transition state")

    class Observed(io.BytesIO):
        def readinto(self, target):
            require(reader.scanner is not None, "library unavailable on current body")
            return super().readinto(memoryview(target)[:9123])

    require(reader._count(Observed(raw), oid) == [8192, 4096, 4096], "inclusive threshold")
    require(reader.remaining == 0 and reader._scratch is scratch, "transition state")
    require({"ctypes", "scan.engine.native", "scan.scanner"} <= sys.modules.keys(), "no switch")
    malformed(reader)
    reader._finish(False)
    require(reader.scanner is None and reader._scratch is None, "reader lifetime")

    # One qualifying header suffices, before the first read of the first body.
    oid, raw = packet(b"\n\t" * (LIMIT // 2))
    for _ in range(2):
        source = Observed(raw + b"trailer")
        require(reader._count(source, oid) == [LIMIT, LIMIT // 2 + 1, LIMIT // 2], "huge count")
        require(source.read() == b"trailer", "short read crossed packet boundary")


def large_commit(repo):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CEILING_DIRECTORIES=str(repo.parent), GIT_NO_LAZY_FETCH="1")

    def git(*args, data):
        cmd = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
               "-c", "protocol.allow=never", "-c", "core.fsmonitor=false", *args]
        return subprocess.run(cmd, input=data, cwd=repo, env=env, check=True,
                              stdout=subprocess.PIPE, timeout=30).stdout.strip()

    obj = git("hash-object", "-w", "--stdin", data=b"\t\xff\0\n" * (LIMIT // 8))
    tree = git("mktree", data=b"".join(b"100644 blob " + obj + b"\t" + path + b"\n"
                                      for path in (b"a.py", b"b.py")))
    who = b"Fixture <test@example.invalid> 1700000000 +0000\n"
    raw = b"tree " + tree + b"\nauthor " + who + b"committer " + who + b"\n\nshared\n"
    return git("hash-object", "-w", "-t", "commit", "--stdin", data=raw)


def main():
    # Reuse the adjacent test's build, mixed-size synthetic fixture and CLI control.
    from scan.engine.check import compile_scan, fixture, run_worker

    script = HERE / "lazy.py"
    worker = NEXT / "limits" / "worker.py"
    with TemporaryDirectory() as temp:
        directory = Path(temp).resolve()
        repo = directory / "demo.git"
        samples = fixture(repo)
        empty = samples[0][0]
        big = large_commit(repo)
        prefix = b"\n".join([big, big, empty]) + b"\n"
        requests = prefix + big + b"\n" + b"".join(oid + b"\n" for oid, _ in samples)
        baseline = run_worker(worker, repo, "chunks", requests)

        cmd = [*ISOLATED, script, "--repo", repo, "--job", "lines", "--stats"]
        plain = subprocess.run(cmd, input=requests, capture_output=True, check=True, timeout=30)
        require((plain.stdout, plain.stderr) == baseline, "no-plan mismatch")

        missing = directory / "missing.so"
        partial = run_worker(worker, repo, "chunks", prefix)
        require(run_worker(script, repo, missing, prefix) == partial, "early load or duplicate work")
        bad = subprocess.run([*cmd, "--plan", missing], input=requests, capture_output=True, timeout=30)
        require(bad.returncode and bad.stdout == partial[0] and b"FileNotFoundError" in bad.stderr,
                "missing library must fail at the crossing")

        for portable in (False, True):
            lib = compile_scan(directory, portable)
            subprocess.run([*ISOLATED, __file__, "--probe", repo, lib, big.decode(), empty.decode()],
                           check=True, timeout=60)
            require(run_worker(script, repo, lib, requests) == baseline, "work or result mismatch")
            print(lib.stem, "passed cold imports, transition, packets, Git outputs and work counts")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--probe"]:
        probe(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4].encode(), sys.argv[5].encode())
    else:
        main()
