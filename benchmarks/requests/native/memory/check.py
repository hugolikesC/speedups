"""Verify a saved memory record offline without loading either extension."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


STAGES = ("baseline", "constructed", "first_with_reply", "first_live", "edit_only",
          "refreshed", "cleared", "rebuilt", "released", "after_gc")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return sha256(raw).hexdigest()


def check_hash(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def nonnegative(value):
    return type(value) is int and value >= 0


def expected(width, count, roots, computed):
    """Reconstruct each path iteratively, before and after the edit."""
    streams = []
    for change in (False, True):
        series = []
        stride = count // (4 * roots)
        for r, start in enumerate(range(0, count // 4, stride)):
            i = start + r % stride
            prior = 0
            for j in range(4):
                index = (37 * i + 17 * j) % width
                local = 5_000_000 if change and not index else 1_000_000 + index
                prior = max(prior, local) + int(computed)
            series.append(prior)
        require(len(series) == roots, "unexpected request count")
        streams.append(series)
    return digest(streams)


def check_blocks(record, method, row, width):
    count, ptr = record["count"], record["pointer_bytes"]
    wanted = dict(inputs=width * ptr)
    if method == "masked":
        words = min(16, width // 64)
        wanted.update(table=count * (record["cell_header_bytes"] + words * 8),
                      last=512 * words)
    elif method == "direct":
        wanted.update(memo=count * ptr, live=count * record["index_bytes"], heights=count)
    else:
        wanted.update(answers=count * ptr, masks=count * ptr, owner=count * ptr,
                      height_storage=row["requested_bytes"]["height_storage"])
        require(wanted["height_storage"] in (count + 1, count + 1 + 4 * ptr),
                "unexpected bytearray backing size")
    require(row["width"] == width and row["requested_bytes"] == wanted, "allocation sizes")
    found = row["observed_blocks"]
    stages = {"constructed", "first_live", "cleared", "released"}
    require(set(found) == stages, "allocation checkpoints")
    for stage, hist in found.items():
        require(set(hist) == {str(n) for n in wanted.values()}
                and all(nonnegative(v) for v in hist.values()), "size histogram")
        if stage == "released":
            continue
        if method == "direct" or stage == "first_live" or (
                method == "python" and stage == "constructed"):
            reserved = wanted.values()
        else:
            reserved = [wanted["inputs"]]
        for size, minimum in Counter(reserved).items():
            require(hist[str(size)] >= minimum,
                    (method, width, stage, "missing expected allocation size", size, minimum))

    # Check the disappearance of large arrays independently of weak references.
    # Do not require equality. Other blocks may share an allocation size.
    expect_drop = Counter(wanted.values())
    if method != "direct":
        expect_drop.subtract([wanted["inputs"]])
    target = "released" if method == "direct" else "cleared"
    for size, minimum in expect_drop.items():
        if size >= 4096 and minimum > 0:
            delta = found["first_live"][str(size)] - found[target][str(size)]
            require(delta >= minimum, (method, width, target, "expected block drop", size))


def verify(record):
    body = {k: v for k, v in record.items() if k != "sha256"}
    require(record["sha256"] == digest(body), "record digest")
    require(record["schema"] == "nested-memory-v1" and record["mode"] in ("quick", "full"),
            "schema or mode")
    count, widths = ((512, [64, 1024]) if record["mode"] == "quick"
                     else (8192, [64, 256, 1024, 4096]))
    require(record["count"] == count and record["widths"] == widths, "design")
    ptr = record["pointer_bytes"]
    require(ptr in (4, 8) and record["index_bytes"] == ptr
            and record["cell_header_bytes"] in ((20, 24) if ptr == 4 else (32,)), "ABI")
    require(set(record["binaries"]) == {"direct", "masked"}
            and len(set(record["binaries"].values())) == 2
            and set(record["sources"]) == {"direct", "masked", "python", "probe"}
            and all(check_hash(v) for group in ("binaries", "sources")
                    for v in record[group].values()), "source or library evidence")
    require(set(record["methods"]) == {"direct", "masked", "python"}, "methods")
    cases = [(w, n, p) for w in widths for n in (32, count // 4) for p in ("borrowed", "computed")]
    answers = [expected(w, count, n, p == "computed") for w, n, p in cases]
    for method, data in record["methods"].items():
        for obj, width in zip(data["blocks"], widths, strict=True):
            check_blocks(record, method, obj, width)
        for trial, case, answer in zip(data["trials"], cases, answers, strict=True):
            require((trial["width"], trial["roots"], trial["payload"]) == case, "trial order")
            require(trial["acyclic_release"] is True and trial["answers_sha256"] == answer,
                    "outputs or lifetime")
            live = trial["current_bytes"]
            first, peak = trial["peak_first_bytes"], trial["peak_through_release_bytes"]
            require(set(live) == set(STAGES) and all(nonnegative(n) for n in live.values())
                    and nonnegative(first) and nonnegative(peak)
                    and first >= max(live[s] for s in STAGES[:3])
                    and peak >= max(first, *(live[s] for s in STAGES[:-1]))
                    and nonnegative(trial["reply_sizeof"]) and trial["reply_sizeof"] >= case[1] * ptr,
                    "inconsistent traced bytes")


def unique(items):
    data = dict(items)
    require(len(data) == len(items), "duplicate JSON key")
    return data


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python3 check.py RECORD.json [MORE.json ...]")
    for path in sys.argv[1:]:
        record = json.loads(Path(path).read_bytes(), object_pairs_hook=unique)
        verify(record)
        print(f"Verified CPython {record['python']} {record['mode']} trace, "
              "answer digests, release probes and expected allocation sizes.")
