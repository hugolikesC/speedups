"""Reproduce the four early counterexamples and the two in-scope repairs."""
from fractions import Fraction
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PREVIOUS = {
    "I": "be2c47aa7900ae74baf98efcf8976c1edb9b018f095de474c6d6df8ad191dfa5",
    "CB": "2323e9734f96af15adeb3e215f60e5a6f4c13058831cd622518ca7659d04b987",
}


def require(ok, description):
    if not ok:
        raise ValueError(description)


def reproduce(code, source, status, *messages):
    command = [sys.executable, "-B", "-S", "-bb", HERE / code / "audit.py",
               ROOT.parent / "programs" / code / "trial.py", source]
    record = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, timeout=120)
    if record.returncode != status or not all(m in record.stdout for m in messages):
        raise ValueError(f"{code} {source.name} changed outcome\n{record.stdout[-1500:]}")
    print(code, source.name, "expected counterexample" if status else "repaired", *messages)


def check_domain():
    spec = spec_from_file_location("study_evaluate", ROOT / "evaluate.py")
    study = module_from_spec(spec)
    spec.loader.exec_module(study)
    study.stamp(("board", ((b"",),), ()))
    study.stamp(("tank", (-2, 0), ((1, 2),)))
    for value in (0.5, 0.6, Fraction(1, 2)):
        try:
            study.stamp(((value,),))
        except ValueError as error:
            require(str(error) == "unsupported type", error)
        else:
            raise ValueError("fractional input now accepted")


def main():
    check_domain()
    for code, digest in PREVIOUS.items():
        archived = HERE / code / "submitted.py"
        require(sha256(archived.read_bytes()).hexdigest() == digest, code)
    reproduce("I", HERE / "I/submitted.py", 1, "MISMATCH on 4 of 4131 jobs")
    reproduce("CB", HERE / "CB/submitted.py", 1, "improved signed 68 checks 14 failures")
    reproduce("I", ROOT / "I/improved.py", 0, "Checked 4131 jobs", "PASS")
    reproduce("CB", ROOT / "CB/improved.py", 0, "improved signed 68 checks 0 failures")
    reproduce("AB", ROOT / "AB/improved.py", 1, "Integer jobs 4552 replies 27517 failing jobs 0",
              "failing jobs 5 differing replies 6", "MISMATCH in complete replies")
    reproduce("Y", ROOT / "Y/improved.py", 1, "PASS 4830 integer jobs",
              "MISMATCH on positive floating frame durations", "fractional deadlines")


if __name__ == "__main__":
    main()
