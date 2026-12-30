"""Check every entry against the same independent specification."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from controls import CONTROLS
from oracle import qualify, self_test

CODES = tuple("D" + chr(65 + j) for j in range(15))


def methods(codes):
    result = dict(CONTROLS)
    for code in codes:
        assert code in CODES
        result[code] = runpy.run_path(str(HERE / "entries" / code / "candidate.py"))["rank"]
    return result


def validate():
    self_test()
    records = {}
    for name, fn in methods(CODES).items():
        if name in CODES:
            path = HERE / "entries" / name / "candidate.py"
        else:
            path = HERE / "controls.py"
        digest = sha256(path.read_bytes()).hexdigest()
        try:
            stats = qualify(fn)
        except AssertionError as e:
            if name in CONTROLS:
                raise
            records[name] = dict(digest=digest, rejected=str(e))
        else:
            records[name] = dict(digest=digest, passed=stats)
    return records


def validate_receipt():
    records = json.loads((HERE / "eligible.json").read_bytes())
    assert set(records) == set(CODES) | set(CONTROLS)
    for name, row in records.items():
        p = HERE / "entries" / name / "candidate.py" if name in CODES else HERE / "controls.py"
        assert row["digest"] == sha256(p.read_bytes()).hexdigest()
    assert all("passed" in records[name] for name in CONTROLS)
    return [name for name in CODES if "passed" in records[name]]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use normal assertion settings")
    rows = validate()
    if sys.argv[1:] == ["--check"]:
        assert rows == json.loads((HERE / "eligible.json").read_bytes())
        print("Passed", validate_receipt())
    else:
        print(json.dumps(rows, indent=2, sort_keys=True))
