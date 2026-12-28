"""Run independent controls against a local object-space record. No native loading."""

import argparse
from copy import deepcopy
import hashlib
from importlib import util
import json
from pathlib import Path
import tracemalloc


def reference(row):
    return json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def fixture_controls(driver, data):
    for params in driver.design(data["mode"] == "quick"):
        name, fields, length = params
        left, right = driver.record(*params), driver.record(*params)
        if list(left.items()) != list(right.items()) or len(left) != fields + 1:
            raise AssertionError((name, "fixture shape"))
        for (k, v), (key, value) in zip(left.items(), right.items()):
            if k == "revision":
                continue
            if k is key or v is value or len(v) != length:
                raise AssertionError((name, "shared or wrong-length text"))
            if name in ("early", "late") and (v.count("\n") != 1 or v[0 if name == "early" else -1] != "\n"):
                raise AssertionError((name, "wrong newline placement"))
    by_case = {r["case"]: r["output_bytes"] for r in data["methods"]["A"]["cases"]}
    if by_case["early"] != by_case["late"] or by_case["early"] != by_case["plain"] + 4:
        raise AssertionError("expected one extra byte for each escaped newline")


def rejected(call, message):
    try:
        call()
    except ValueError as exc:
        if message not in str(exc):
            raise AssertionError(("unexpected rejection", message, str(exc))) from exc
    else:
        raise AssertionError(("missed rejection", message))


def record_controls(driver, data):
    def altered(edit, reason, resign=True):
        copy = deepcopy(data)
        edit(copy)
        if resign:
            del copy["sha256"]
            raw = json.dumps(copy, sort_keys=True, separators=(",", ":")).encode()
            copy["sha256"] = hashlib.sha256(raw).hexdigest()
        rejected(lambda: driver.validate(copy), reason)

    altered(lambda d: d.update(machine="changed"), "checksum", False)
    altered(lambda d: d["sources"].pop("build.py"), "sources")
    altered(lambda d: d["methods"].pop("B"), "inventory")
    altered(lambda d: d["methods"]["B"].update(binary_sha256=d["methods"]["A"]["binary_sha256"]),
            "fingerprint")
    altered(lambda d: d["methods"]["A"]["cases"].pop(), "case count")

    def first(d):
        return d["methods"]["Joint"]["cases"][0]

    altered(lambda d: first(d).update(tiny_bytes=0), "tiny_bytes")
    altered(lambda d: first(d)["answers_sha256"].reverse(), "answers_sha256")
    altered(lambda d: first(d).update(key_growth=first(d)["key_growth"] + 1), "key sizes")
    altered(lambda d: first(d)["live"].update(released=False), "live bytes")
    altered(lambda d: first(d)["live"].update(first_reply=first(d)["peaks"]["first"] + 1),
            "first peak")
    altered(lambda d: first(d)["drop_live"].update(reply=first(d)["drop_peak"] + 1),
            "second trace peak")
    rejected(lambda: json.loads('{"mode":"quick","mode":"full"}', object_pairs_hook=driver.unique),
             "duplicate")
    if driver.report(data) != driver.report(json.loads(json.dumps(data, sort_keys=True))):
        raise AssertionError("report depends on JSON object order")


def writer_controls(driver):
    # Construct this small case independently, including its reference bytes.
    params = ("short-values", 2, 12)
    data = {"revision": 1, "field-0000": "δδδδδδδδ0000", "field-0001": "δδδδδδδδ0001"}
    expected = (reference(data), reference({**data, "revision": 2}), reference({"revision": 3}))

    class Writer:
        calls = 0

        def encode(self, row):
            self.calls += 1
            answer = reference(row)
            if self.calls != fault:
                return answer
            if fault == 1:
                return json.dumps(row, ensure_ascii=True, separators=(",", ":")).encode()
            if fault == 2:
                return bytearray(answer)
            if fault == 3:
                return expected[0]  # Missed revision.
            return answer + b"\n"

        def clear(self):
            pass

    if tracemalloc.is_tracing():
        raise RuntimeError("run in a fresh interpreter without tracing")
    fault = 0
    driver.keep_trace(Writer, params, expected)
    driver.drop_trace(Writer, params, expected[0])
    for fault in (1, 2, 3, 4):
        rejected(lambda: driver.keep_trace(Writer, params, expected), "wrong output bytes")
    fault = 1
    rejected(lambda: driver.drop_trace(Writer, params, expected[0]), "wrong output bytes")
    if tracemalloc.is_tracing():
        raise AssertionError("trace left active")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    spec = util.spec_from_file_location("space_driver", Path(__file__).with_name("driver.py"))
    driver = util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    data = driver.read(args.file)
    fixture_controls(driver, data)
    record_controls(driver, data)
    writer_controls(driver)
    print("Passed record, report-order and simulated writer controls.")


if __name__ == "__main__":
    main()
