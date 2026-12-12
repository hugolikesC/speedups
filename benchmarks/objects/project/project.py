"""Three flat exports of previously recorded public results."""

from hashlib import sha256
import json
from pathlib import Path


# Paths under benchmarks/ at 8bb179f. Hash the actual source bytes.
PINS = {
    "requests/test-313.json": "52b2b115a330cfcbfeb60a8c50976d62d7e3535493d4f7c9b6e47a154b154934",
    "pipeline/py313.json": "24e26652ef238021da60244b598f893af25032c1445cb0957506283dc9b36397",
    "pipeline/accelerated/startup/package-313.json":
        "5ac3379a3f367306ed3ee02468b3aea546c9d2d66de7a4bea5c08347f58c73e3",
    "pipeline/accelerated/startup/package-315.json":
        "841ae2b55eb144e20696933d1dc03dd9d806d3d3dea42ff83c9c367a249c1d12",
}


def _read(name):
    data = (Path(__file__).resolve().parents[2] / name).read_bytes()
    if sha256(data).hexdigest() != PINS[name]:
        raise ValueError(f"unexpected bytes in {name}")
    return json.loads(data)


def _rounds(report):
    """A case header followed by one wide timing row per recorded round."""
    for name, case in report["cases"].items():
        header = {"case": name, "kind": "info"}
        for key, value in case["info"].items():
            if key == "calls":
                for method, count in value.items():
                    header[f"calls.{method}"] = count
            else:
                header[key] = value
        yield header
        for index, trial in enumerate(case["rounds"]):
            row = {"case": name, "kind": "round", "round": index, "checked": trial["checked"]}
            for method in trial["order"]:
                row[f"ns.{method}"] = trial["ns"][method]
            yield row


def _samples(report):
    """A long table of individual samples with optional case-level counts."""
    for name, case in report["cases"].items():
        calls = case["info"]["calls"]
        for index, trial in enumerate(case["rounds"]):
            for position, method in enumerate(trial["order"]):
                first, second = trial["ns"][method]
                row = {"case": name, "round": index, "position": position, "method": method,
                       "ns[0]": first, "ns[1]": second}
                if method in calls:
                    row["case_calls"] = calls[method]
                yield row


def _startup(report):
    """Keep build details separate from the recorded process samples."""
    yield {"python": report["python"], "kind": "extension", **report["extension"]}
    for sample in report["samples"]:
        yield {"python": report["python"], "kind": "sample", **sample}


def cases(seed):
    """Return new lists and dictionaries each time. Archived order fixes the stream."""
    requests, pipeline, py313, py315 = map(_read, PINS)
    return {
        "project-request-rounds": list(_rounds(requests)),
        "project-pipeline-samples": list(_samples(pipeline)),
        "project-startup-events": [*_startup(py313), *_startup(py315)],
    }
