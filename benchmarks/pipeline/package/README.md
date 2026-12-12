# Check the public fixed-row writer

Run from the repository root with Python 3.10+ and the standard library.

```sh
python3 -B benchmarks/pipeline/package/check.py
```

The [script](check.py) calls `check(factory)`. A factory takes a tuple of
distinct string labels and returns an instance with `encode(values)`,
`encode_trusted(values)` and `clear()`. The command uses
`speedups.FixedRows`. The tests use only those public operations.

Each valid call is compared with a fresh mapping from labels to scalar
values, sorted by original label and serialized with compact ASCII
`json.dumps` plus LF. The result must be an exact `bytes` object.
A literal test covers two different labels that serialize to the same
escapes. The single character U+10000 and the explicit surrogate pair
U+D800 U+DC00 sort on opposite sides of U+E000 in Python.

## Cases

- Streams use 21 widths from zero to 257. They alternate checked and
  trusted calls, reuse a tuple, copy equal values, make one edit at a
  time, replace whole rows and restore old values. Two instances use
  opposite label orders. Double resets and retained replies check that
  one stream can restart while the other keeps running.
- Valid values include both integer limits, null, all ASCII code points,
  lone surrogates and Unicode text in different normalization forms.
  Separately constructed equal strings of 262,144 characters are followed
  by an edit to the last character and a reversion.
- Checked calls reject 23 invalid replacements at each of 17 positions,
  both alone and surrounded by legal changes. Some replacements compare
  equal to cached integers in Python, such as `True`, `1.0` and `1+0j`
  in place of `1`. The check expects validation before cache equality.
  It includes subclasses whose comparison, hashing or iteration would
  raise, and an object reporting a misleading `__class__`.
- Both modes reject a wrong container with `TypeError` and a wrong tuple
  width with `ValueError`. Only the checked mode receives invalid scalar
  values. Out-of-range plain integers require `ValueError`, other scalar
  types require `TypeError`. Valid requests after each failure must still
  work. The constructor also rejects duplicate labels and wrong types.

The expected counts are 2,840 checked replies, 2,472 trusted replies
and 868 rejections. The checks cover observable behavior. They do not
assume a cache layout, enforce allocation limits or measure speed.

## Measure complete applications

The [recorded package comparison](RESULTS.md) applies the [plan](PLAN.md)
to both the public writer and the graph engine. The input programs and
both seeds are the same as in the [original trial](../PLAN.md). Recheck
the clocks and every full answer from this directory without measuring
new times.

~~~sh
python3 -B tables.py
python3 -B compare.py --verify py313.json
~~~

For a new recording choose an unused output path.

~~~sh
PYTHONHASHSEED=280173 python3 -B compare.py --out local.json
~~~
