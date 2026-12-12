# Ordered UTF-8 object writer audit

Run the self-test with CPython 3.10+ and the standard library.

```sh
python3 -I -B -S -bb -W error check.py
```

To check a writer, import `exercise` from `audit.py` and call `exercise(make)`.
The zero-argument factory must return independent objects with `encode(record)`
and `clear()`. The audit returns integer counts and raises `AssertionError`
on a mismatch. Byte diagnostics include the case, the first differing offset
and short slices of the expected and observed replies.

## What counts as correct

An ordinary `dict` has plain string keys. Values are plain strings, signed
64-bit integers, booleans or `None`. All strings contain only Unicode scalars.
Each call must return plain `bytes` equal to the following expression.

```python
json.dumps(record, ensure_ascii=False, allow_nan=False,
           separators=(",", ":")).encode("utf-8")
```

Wrong types, including subclasses, require `TypeError`. Out-of-range integers
and surrogate code points require `ValueError` or a subclass. A writer may
drop its entire cache after an error. `clear()` releases retained payloads
and returns `None`.

## Coverage

- One dictionary visits every directed transition among 41 small records,
  including repeats. Of the 1,681 transitions, 232 compare equal as Python
  dictionaries yet require different bytes because of order, boolean versus
  integer values, or both.
- Rotations cover every pair of position, key and typed value across 31
  positions. Each dense frame has a single-edit follow-up. Other streams
  cover split dictionaries, reinsertions, width changes up to 1,025 fields
  and seeded changes of labels and values.
- Byte cases include all ASCII codes, raw DEL, quotes, backslashes, embedded
  newlines, differences after NUL, multibyte text and escape expansion past
  64 KiB. Integer checks include both signed limits and the adjacent errors.
- Rejection checks use hostile comparisons, hashes and conversions, repeated
  failures and immediate retries after a mixed edit. The caller reuses the
  same dictionary and retains every successful reply for later comparisons.

On GIL CPython the self-test checks 2,781 replies, 309 rejections, 47 clears
and 18 reference-count comparisons per control. A handwritten encoder and
a one-frame cache must pass. All 34 deliberately faulty variants must fail
for the expected reasons.

Reference checks sample caller dictionaries after calls and keys, values and
replies after clears, including error paths. They run only on GIL CPython
with `sys.getrefcount`. These checks cannot prove an asymptotic space bound
or detect every copied history, transient mutation or native allocation.
The suite tests correctness only and makes no performance claim.
