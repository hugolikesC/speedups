"""Build the distribution version with a strict source character check."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from shutil import copyfile
from subprocess import run, PIPE
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def prepare(target, existing=False):
    for line in (HERE/"candidate.sha256").read_text(encoding="ascii").splitlines():
        digest, name = line.split()
        if sha256((HERE/name).read_bytes()).hexdigest() != digest:
            raise ValueError("frozen source mismatch: " + name)
    if not existing:
        run(["cargo","build","--manifest-path",ROOT/"Cargo.toml","--release",
             "--locked","--lib","--target-dir",target],check=True)
    # Reuse the recorded build with one additional rejection in a temporary
    # copy, keeping both the timing source and its checksum list intact.
    with TemporaryDirectory() as tmp:
        top = Path(tmp)/"native"
        src = top/"hybrid/binding/ordinary/command"
        src.mkdir(parents=True)
        copyfile(ROOT.parent/"reader.rs", top/"reader.rs")
        copyfile(ROOT/"interpreter.rs", top/"hybrid/interpreter.rs")
        for name in ("main.rs","build.py"):
            copyfile(HERE/name,src/name)
        text = (HERE/"lower.rs").read_text(encoding="utf-8")
        marker = "    let text = std::str::from_utf8(input)"
        if text.count(marker) != 1:
            raise ValueError("unexpected reader")
        guard = '''    if input.iter().any(|&b| !matches!(b, 9 | 10 | 13 | 32..=126)) {
        return Err("unsupported ASCII control character".into());
    }
'''
        (src/"lower.rs").write_text(text.replace(marker,guard+marker),encoding="utf-8")
        return run_path(str(src/"build.py"))["build"](target, existing=True)


def regression(exe):
    # A form feed resets the indentation column for Python. Reject it before
    # skipping the body of a later helper, including a hidden redefinition.
    source = (b"def solve(n):\n    s = 0\n    for i in range(n):\n"
              b"        s += 1\n    return s\ndef helper():\n    return 0\n")
    hidden = source + b"    \x0cdef solve(n):\n    return 123\n"
    scope = {}
    exec(hidden,scope)
    assert scope["solve"](4) == 123
    with TemporaryDirectory() as tmp:
        file = Path(tmp)/"test.py"
        for data,expected in ((source,b"4\n"),(source.replace(b"\n",b"\r\n"),b"4\n"),
                              (hidden,None),(source+b"# \x1b\n",None)):
            file.write_bytes(data)
            p = run([exe,file,"solve","4"],stdout=PIPE,stderr=PIPE)
            if expected is None:
                assert p.returncode == 1 and not p.stdout
                assert p.stderr == b"looprun: unsupported ASCII control character\n"
            else:
                assert p.returncode == 0 and not p.stderr and p.stdout == expected


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("target",type=Path)
    parser.add_argument("--existing",action="store_true",help="use a verified matching StepFast build")
    opt = parser.parse_args()
    exe = prepare(opt.target.resolve(),opt.existing)
    regression(exe)
    print(exe)
