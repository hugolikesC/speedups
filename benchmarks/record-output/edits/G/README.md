# Byte-for-byte checks for JSON record edits

A snapshot can be unchanged even though its next edit must behave differently.
In Python, the two-character name `"\ud800\udc00"` and the one-character name
`"\U00010000"` have identical ASCII JSON escapes. Replace the former with the
latter while keeping the value 7. The reply stays identical. Now insert
`"\ue000"`. Its raw name sorts after the old name and before the new one.
An encoder that discarded the apparently unchanged edit will put the new
record on the wrong side.

## Run

Use Python 3.10 or later with the standard library. Both commands run the
standalone self-test. The second also treats accidental bytes and text
comparisons as errors.

```sh
python3 -B check.py
python3 -B -bb check.py
```

To test an encoder, pass its zero-argument factory to `audit.exercise`.

```python
from audit import exercise, reference

print(exercise(reference))  # 2080
# With your own factory in scope, call exercise(make).
```

Each `make()` starts empty. Each `apply(changes, removed)` removes all named
records if present, then writes every entry in the changes dict. The removal
tuple can contain duplicates. The return value must be plain `bytes` containing
the complete compact ASCII JSON array of `[name, value]` pairs followed by
one LF. Sort the outer records by raw Python string order and preserve the
insertion order of every nested dict. Previously submitted objects belong
to the caller and may change as soon as the call returns.

The reference makes a fresh deep copy of each update and renders the whole
state with `json.dumps`. The audit checks replies immediately and again after
all calls. It tracks the order and identities of links in caller-owned lists
and dicts, taking fresh snapshots after intentional caller edits. Failures
identify the stream and zero-based frame. A byte mismatch also reports the
first differing offset and short excerpts.

## Coverage

The 2,080 calls use 11 fresh encoder instances, including two used in turn
to check for shared state.

* A record contains two exact copies of a different top-level row. Searching
  for the first matching bytes would patch a nested value. Other frames put
  two distinct raw names with identical row bytes side by side.
* The caller reuses an edit dict, a payload dict and a shared list for over
  1,024 calls. A second trace edits shared children in place, resubmits just
  one record and later uses an old payload as the top-level edit dict.
* Other cases cover empty and reconstructed names, long prefixes, lone
  surrogates, all ASCII controls, 32 nested containers, booleans versus
  integers and both integer limits of ±10¹⁸. The large table goes from one
  edit to 257 and back, changes 129 names at constant size, empties and
  refills, then crosses the 256-row boundary in both directions.

One stream covers all 900 labelled transitions in a small model. Each of
two names can be absent or hold one of two Python-equal dicts with distinct
JSON bytes. Each name has ten possible actions. Omit it, delete it one to
three times, or write either value after zero to two deletions. There are
nine states and 100 joint actions. Each local action set has one identity
and three ways to force each destination. Equal in-degree and out-degree
and full connectivity allow an Euler circuit from the empty state. It
visits each labelled edge once without resetting the encoder.

## Verification and limits

`check.py` independently writes JSON tokens, freezes rows on receipt and sorts
by code points. It checks hand-written byte strings, transition coverage,
edit widths and caller reuse. Both correct encoders must pass and 27 faulty
ones must fail with the expected diagnostics.

These synthetic checks cover a finite set of histories. They cannot prove
bounded memory, detect every transient mutation or rule out retained references
that never affect behaviour. The audit stores old replies for comparison.
Keep it outside timed runs.
