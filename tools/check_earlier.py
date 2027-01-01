"""Run the archived prototypes' synthetic checks in a trusted source checkout."""
from pathlib import Path
from shutil import copyfile
from string import ascii_uppercase
from subprocess import PIPE, STDOUT, run
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "benchmarks"
RANGES = BASE / "accelerator/range-sums"
STEPS = BASE / "accelerator/step-command"
INTERVAL = BASE / "intervals/next"
KERNELS = BASE / "general/convergence/next/kernels"
READERS = "D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split()
CANDIDATES = "A B D F H J K L M N O P Q R S".split()
REVIEWS = "A C CU D H K L M N O P S".split()
NATIVE = [*ascii_uppercase[19:], *("A" + k for k in ascii_uppercase)]


def invoke(folder, command):
    p = run(command, cwd=folder, stdout=PIPE, stderr=STDOUT, timeout=180)
    if p.returncode:
        sys.stderr.buffer.write(p.stdout)
        p.check_returncode()


def python(script, *args):
    invoke(script.parent, [sys.executable, "-B", "-S", "-bb", "-X", "dev", script, *args])


def examples():
    for slot in READERS:
        for kind in ("readers", "edgecases"):
            python(RANGES / kind / slot / "check.py")
    python(RANGES / "check_readers.py")
    print("48 local suites and 4,608 comparisons of readers and examples", flush=True)
    for slot in ("A", "C"):
        python(BASE / "decisions/policies" / slot / "check.py")
    python(BASE / "general/applications/native/check.py")
    python(BASE / "general/convergence/next/check.py")
    python(BASE / "general/improvements/BC/check.py",
           BASE / "general/programs/BC/trial.py", BASE / "general/challenge/BC/competitor.py")
    python(BASE / "general/wordcounts/transfer/entries/C/check.py")
    python(BASE / "guarded/auto/test_trial.py")
    print("Seven policy, application and experiment checks", flush=True)
    original = INTERVAL.parent / "interval.py"
    for slot in CANDIDATES:
        python(INTERVAL / slot / "check.py", original)
    for slot in REVIEWS:
        python(INTERVAL / "reviews" / slot / "audit.py", original, INTERVAL / "A/candidate.py")
    print("15 interval checks and 12 reviews using candidate A", flush=True)


def registry(folder):
    # Write only to a temporary tree. The generator tests for each Go file.
    paths = [*ROOT.glob("speedups/*.py"), *(STEPS.parent / "periodic").glob("*.py"),
             STEPS / "registry.py", STEPS / "cases.py", *STEPS.glob("engines/*/candidate.go")]
    for path in paths:
        dest = folder / path.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        copyfile(path, dest)
    saved = STEPS / "cmd/trial/registry.go"
    target = folder / saved.relative_to(ROOT)
    target.parent.mkdir(parents=True)
    python(folder / STEPS.relative_to(ROOT) / "registry.py")
    if saved.read_bytes() != target.read_bytes():
        raise ValueError("Step registry differs")
    print("Step registry reproduced byte for byte", flush=True)


def native(folder):
    for name in NATIVE:
        source = KERNELS / name
        exe = folder / ("example-" + name)
        invoke(source, ["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-pedantic",
                        "check.c", "kernel.c", "-o", exe])
        invoke(source, [exe])
    print("33 C implementations passed their supplied examples", flush=True)


if __name__ == "__main__":
    examples()
    with TemporaryDirectory() as tmp:
        registry(Path(tmp))
        native(Path(tmp))
