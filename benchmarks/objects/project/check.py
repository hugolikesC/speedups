"""Verify the public projections and ordered UTF-8 output without timing."""

from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


# Records, fields, bytes, adjacent changes of ordered keys, digest of joined replies.
EXPECTED = {
    "project-request-rounds": (240, 3000, 68085, 239,
        "996cc48c4c7625f83c7468a229a2af04ad8e5a896422a263a9fa08c488c0fcb7"),
    "project-pipeline-samples": (1584, 10098, 157078, 784,
        "bca7a81b4b9c9f953ceda4ef4e8f9e08c233f4d8870e9bffa402665464b62f84"),
    "project-startup-events": (314, 2508, 56518, 3,
        "f1559a320efc2782cb207ddfa5b8acf7b8af006efcad53aff9588c955e23490f"),
}


def signature(rows):
    if type(rows) is not list or len({id(r) for r in rows}) != len(rows):
        raise AssertionError("expected a list of independent records")
    total = fields = changes = 0
    previous = None
    digest = sha256()
    for row in rows:
        if type(row) is not dict or not all(type(k) is str for k in row):
            raise AssertionError("expected a plain dictionary with string keys")
        for value in row.values():
            if type(value) is int:
                if not -(2**63) <= value < 2**63:
                    raise AssertionError("integer out of range")
            elif value is not None and type(value) not in (str, bool):
                raise AssertionError("invalid scalar")
        keys = tuple(row)
        changes += previous is not None and previous != keys
        previous = keys
        fields += len(row)
        out = json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        raw = out.encode("utf-8")
        total += len(raw)
        digest.update(raw)
    return len(rows), fields, total, changes, digest.hexdigest()


def verify_projection(streams, base):
    def read(name):
        return json.loads((base / name).read_bytes())

    headers, rounds = {}, {}
    for row in streams["project-request-rounds"]:
        name = row["case"]
        if row["kind"] == "info":
            headers[name] = {k[6:]: v for k, v in row.items() if k.startswith("calls.")}
        else:
            rounds[name, row["round"]] = [(k[3:], v) for k, v in row.items() if k.startswith("ns.")]
    for name, case in read("requests/test-313.json")["cases"].items():
        if headers[name] != case["info"]["calls"]:
            raise AssertionError(("header", name))
        for i, trial in enumerate(case["rounds"]):
            if rounds[name, i] != [(m, trial["ns"][m]) for m in trial["order"]]:
                raise AssertionError(("execution order", name, i))

    rows = streams["project-pipeline-samples"]
    counts = {}
    for row in rows:
        key = row["case"], row["round"]
        if row["position"] != counts.get(key, 0):
            raise AssertionError(("missing sample", key))
        counts[key] = row["position"] + 1
    source = read("pipeline/py313.json")["cases"]
    for row in rows:
        case = source[row["case"]]
        trial = case["rounds"][row["round"]]
        method = trial["order"][row["position"]]
        if row["method"] != method or [row["ns[0]"], row["ns[1]"]] != trial["ns"][method]:
            raise AssertionError(("timing pair", row))
        if row.get("case_calls") != case["info"]["calls"].get(method):
            raise AssertionError(("call count", row))

    rows = iter(streams["project-startup-events"])
    for version in ("313", "315"):
        report = read(f"pipeline/accelerated/startup/package-{version}.json")
        for item in (report["extension"], *report["samples"]):
            row = next(rows)
            if row["python"] != report["python"] or list(row.items())[2:] != list(item.items()):
                raise AssertionError(("startup", version, row))


def main():
    here = Path(__file__).resolve()
    cases = run_path(str(here.with_name("project.py")))["cases"]
    for seed in (1, 2):
        streams = cases(seed)
        if type(streams) is not dict or list(streams) != list(EXPECTED):
            raise AssertionError("unexpected streams")
        verify_projection(streams, here.parents[2])
        for name, rows in streams.items():
            measured = signature(rows)
            if measured != EXPECTED[name]:
                raise AssertionError((name, measured))
            if seed == 1:
                print(name, *measured)
                rows[0].clear()  # Each call must return fresh records.


if __name__ == "__main__":
    main()
