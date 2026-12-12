# Checking adaptive evaluation after edits

Run `python3 -B check.py` in this directory with CPython 3.10 or newer. The self-test accepts three legal strategies and catches 18 deliberately broken ones. To check a runner directly, use `from probe import audit` and call `audit(run)`. Success returns a JSON-compatible dictionary with `ok` set to true. A detected violation raises an exception.

The optional command `PYTHONHASHSEED=280173 python3 -B check.py --public ../..` replays the public controls and candidates from this directory in the published tree. It exits with status 1 if any method fails. A known failure in the original E is reproduced below. The self-test needs no public checkout.

## A four-frame failure

A silent edit changes a result. Looking up the changed ID alone succeeds, yet reusing the original panel can bring back the old answer.

```python
names = list(map(str, range(24)))
frames = [
    ({}, names),
    ({"0": 5}, []),
    ({}, ["0"]),
    (dict.fromkeys(names[3:], 1), names),
]
rows = list(run(lambda q, read: read(q), {}, iter(frames)))
assert rows[2] == [5]
assert rows[3][0] == 5
```

The original E returned `None` at the final position zero. A second example got `False` where integer zero was required. A third revives stale values after two type changes and a deletion. A cached answer for the singleton can be current even while the matching saved panel slot is stale.

The optional replay also tests a plain, uninstrumented field lookup on 143 widths, each with and without the singleton. These include widths 24 through 160 and six larger widths up to 4,095. On CPython 3.15.3 the original E failed all 143 with the singleton and passed all 143 without it. Direct, flush, validate, indexed, A, B and trie passed both groups and the main probe. These are correctness checks on synthetic data.

## What the probe observes

The 13 streams include 4,337 frames, 3,650 empty request lists and 42,033 outputs. Direct evaluation uses 52,392 reads. A separate state applies the full edit before each frame. It records the expected output and ordered reads for every distinct request. The observer checks each returned field, including repeated and ignored reads. It counts calls and reads without using counters to choose answers.

A new combination of request and read trace needs an evaluation. Otherwise an opaque evaluator could differ on that trace alone without changing any previously observed result. The probe counts 5,519 such combinations and 11,391 corresponding reads across cold runs. A legal implementation may repeat or reorder calls, copy equal IDs, retain older branches or discard entries and evaluate again. The self-test includes a policy that evaluates every occurrence twice in reverse order.

One input frame may be primed. Pulling another before yielding its predecessor fails. Each output must be a fresh list with the exact types and values in order. Earlier outputs and original inputs are checked again across runs. Two cold runs share the same evaluator object. The probe imposes no eviction deadline or heap limit.

The cost mix ranges from read-free answers to counting characters in large changing fields, following up to 1,500 reads and processing 8,209 requests in one frame. No clock is replaced and no timing threshold determines success. Instrumentation can affect adaptive choices. Finite checks cannot exercise every timing path, observe unused retained state or detect every transient mutation.
