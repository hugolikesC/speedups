"""Verify the sealed exports with a fixed pair of reproducibility seeds."""

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import random
import re


def local_generator():
    spec = spec_from_file_location("sealed_objects", Path(__file__).with_name("workloads.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.cases


SEEDS = (1, 2)
NAMES = ("cold-chain", "locale-pack", "bike-docks", "ledger", "publication")
LABEL = re.compile("[a-z]+(?:-[a-z]+)*")
EXPECTED = {
    (1, "cold-chain"): "50c871ef4d657ab923d65a059dd163ee9abc50e84facb676b4275c0d6e4734f2",
    (1, "locale-pack"): "23c3f3af60c6952c175faf10e550dd55f83a92e73cb8689c9cfe9397c3b7a0d6",
    (1, "bike-docks"): "8a6dd2f2c52c79f9b9184aab83adc4c676663fe19ed3ec39b24638d5fbcf33e6",
    (1, "ledger"): "6277828c95f78d4ddd113960bf09a1bdf08779a1dc38b57e2cdb2062c51e1bb1",
    (1, "publication"): "8968f35972c9e35bc666481b0744ace03960c29dfc56249ae7e96e09e0516bc9",
    (2, "cold-chain"): "1511cd14056068453e89b29b6b095f94ddeea753f0ef4e0ea5f8318d7329d704",
    (2, "locale-pack"): "751cf4e61fe81941532c2a25262c6736ab3df0bc8c849a8a19d193185cc23fb0",
    (2, "bike-docks"): "47fb5c1c85dad5fb0a7491cd1787a80adf2351d2219cda94739cf2e45e15d0bb",
    (2, "ledger"): "102f1f6e8e69a6b006fc20dc0977fca1e469068ace309e4afe8fdb65c077e68b",
    (2, "publication"): "76a11604d3f2457ea20fe0e82851241e582944347104da735c6732c29330fb93",
}


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def verify(streams, seed, libraries=False):
    """Return each stream's record count, byte count and compact output digest."""
    if libraries:
        import orjson
        import ujson

    require(seed in SEEDS, "unsupported verification seed")
    require(type(streams) is dict and tuple(streams) == NAMES, "stream order")
    result = {}
    seen = set()
    for name, rows in streams.items():
        require(type(rows) is list and 100 <= len(rows) <= 512, (name, "record count"))
        require(LABEL.fullmatch(name), (name, "label"))
        kinds = {}
        schemas = set()
        ordered = set()
        unique = set()
        size = 0
        digest = sha256()
        for i, record in enumerate(rows):
            note = (seed, name, i)
            require(type(record) is dict and record and id(record) not in seen, note)
            seen.add(id(record))
            schemas.add(frozenset(record))
            ordered.add(tuple(record))
            for key, value in record.items():
                require(type(key) is str and len(key) <= 24 and LABEL.fullmatch(key), note)
                require(value is None or type(value) in (bool, str) or
                        (type(value) is int and -(1 << 63) <= value < (1 << 63)), note)
                kinds.setdefault(key, set()).add(type(value))
            encoded = json.dumps(record, ensure_ascii=False, allow_nan=False,
                                 separators=(",", ":")).encode("utf-8", "strict")
            if libraries:
                require(orjson.dumps(record) == encoded, (*note, "orjson"))
                text = ujson.dumps(record, ensure_ascii=False, escape_forward_slashes=False)
                require(text.encode("utf-8") == encoded, (*note, "ujson"))
            size += len(encoded)
            digest.update(encoded)
            unique.add(encoded)

        # A relative-order change among shared fields is stronger than merely
        # introducing a new field at the beginning or end of an otherwise fixed row.
        common = set.intersection(*(set(keys) for keys in schemas))
        projected = {tuple(k for k in order if k in common) for order in ordered}
        require(len(schemas) >= 2 and len(projected) >= 2, (name, "key variation"))
        require(set.union(*kinds.values()) == {str, int, bool, type(None)}
                and any(len(types) > 1 for types in kinds.values()), (name, "types"))
        require(len(unique) == len(rows), (name, "duplicate reply"))
        require(50_000 <= size <= 2**20, (name, "stream size"))
        require(digest.hexdigest() == EXPECTED[seed, name], (seed, name, "digest"))
        result[name] = len(rows), size, digest.hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--libraries", action="store_true", help="also compare installed orjson and ujson")
    options = parser.parse_args()
    cases = local_generator()
    if options.libraries:
        import orjson
        import ujson
        print("Comparing orjson", orjson.__version__, "and ujson", ujson.__version__)
    for seed in SEEDS:
        state = random.getstate()
        data = cases(seed)
        require(random.getstate() == state, "changed shared random state")
        summary = verify(data, seed, options.libraries)
        for name, (count, size, digest) in summary.items():
            print(seed, name, count, size, digest)
        # Mutating a returned snapshot must have no effect on a fresh generation.
        for rows in data.values():
            rows[0].clear()
        require(verify(cases(seed), seed) == summary, "unstable after mutation")


if __name__ == "__main__":
    main()
