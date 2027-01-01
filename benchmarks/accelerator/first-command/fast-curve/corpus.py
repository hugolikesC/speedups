"""Build in a temporary directory or exercise the exact reference corpus."""
from argparse import ArgumentParser
import json
from pathlib import Path
import os
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "piecewise" / "command"
sys.path.insert(0, str(ROOT / "kernels"))
from problems import BATCHES, study, challenge
from reference import jobs


# Omit the study-only build constraint to reproduce the measured source bytes.
def build(dest):
    with TemporaryDirectory() as dirname:
        folder = Path(dirname)
        files = ["curve.go", "polynomial.go", "read.go"]
        for name in files:
            src = (HERE.parent / "curve" / name).read_text()
            assert src.count("package curve") == 1
            (folder / name).write_text(src.replace("package curve", "package main"))
        (folder/"bench.go").write_bytes((HERE/"bench.go").read_bytes().removeprefix(b'//go:build speedups_study\n\n'))
        files.append("bench.go")
        env = dict(os.environ, GOWORK="off", CGO_ENABLED="0", GOPROXY="off", GOTOOLCHAIN="local")
        run(["go", "vet", *files], env=env, cwd=folder, check=True)
        run(["go", "build", "-trimpath", "-buildvcs=false", "-o", str(dest.resolve()), *files],
            cwd=folder, env=env, check=True)
        print("Built the comparison program")


def raw(n, e):
    return json.dumps([n, e], separators=(",", ":")).encode("ascii")


def cases():
    for phase in ("initial", "transfer"):
        for (_, name, n, seed), e, answer in study(phase):
            yield (phase, name, n, seed), raw(n, e), str(answer)
    for i, (n, e, answer) in enumerate(challenge()):
        yield ("boundary", str(i), n, 0), raw(n, e), str(answer)


def verify(binary, command):
    total = 0
    for group, factory, count in BATCHES:
        payload = []
        packets = []
        for i, (n, e, answer) in enumerate(factory()):
            data = raw(n, e)
            job = dict(Label=f"{group}/{i}", Data=data.decode("ascii"), Want=str(answer), Order=list(range(4)))
            payload.append(json.dumps(job).encode("ascii") + b"\n")
            packets.append((data, str(answer).encode("ascii")))
        assert len(payload) == count
        r = run([str(binary), "check"], input=b"".join(payload), stdout=PIPE, check=True, timeout=180)
        assert r.stdout == f"{count}\n".encode("ascii")
        for i in range(0, count, 128):
            rows = packets[i:i+128]
            r = run([str(command), "--batch", "-"], input=b"".join(b+b"\n" for b, _ in rows),
                    stdout=PIPE, stderr=PIPE, check=True, timeout=20)
            assert not r.stderr and r.stdout == b"".join(a+b"\n" for _, a in rows)
        total += count
        print(group, count, "cases passed", flush=True)
    assert total == 5568
    print("Verified four in-memory routes, escaped inputs and 5,568 batched outputs")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("build", "check"))
    p.add_argument("binary", type=Path)
    p.add_argument("--command", type=Path)
    a = p.parse_args()
    if a.mode == "build":
        build(a.binary)
    elif a.command:
        verify(a.binary.resolve(strict=True), a.command.resolve(strict=True))
    else:
        p.error("check needs --command")
