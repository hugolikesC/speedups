# Checked integer patches for fixed JSON rows

This is an experimental drop-in `rows.c` for the `_fastrows` extension.
It keeps `make(names)`, `writer.encode(values)` and `writer.clear()` and the
original string and label handling. Names form an exact tuple of distinct
plain strings. Each value tuple has the same width and contains plain strings,
`None` or exact integers from −10¹⁸ through 10¹⁸. Each reply is a complete
immutable ASCII JSON array of name/value pairs sorted by name, followed by LF.

## Changes

- Each sorted field remembers its last validated C integer. After the usual
  identity shortcut, new exact integers go through
  `PyLong_AsLongLongAndOverflow` and the original bounds checks. Only a
  previous exact integer enables a numerical comparison against that slot.
  Booleans and subclasses cannot pass as equal integers.
- A changed integer needs only its checked number and decimal width in
  scratch. The writer computes width in groups of four digits. It writes
  digit pairs directly into the final allocation using a 200-byte table,
  `memcpy` and a single leading digit when needed. There is no alignment or
  byte-order assumption. Negating the accepted minimum is safe in `long long`.
  On ordinary 64-bit ABIs the combined field and patch structs shrink from
  88 to 80 bytes per slot.
- Start with the old reply size, or the empty-payload layout on the first
  call. For each resized field subtract the old span and accumulate its
  new width separately with overflow checks. The removed spans are disjoint.
  Both remaining and added bytes are nonnegative parts of the new size,
  whose sum is also checked before allocation.
- If every replacement is an integer and the added count is zero, every
  changed width is preserved. A resized integer would add at least one
  byte. Copy the old reply once and write the replacements at the existing
  offsets. Exchanging 9 and 10 between two slots keeps the total size but
  changes individual widths, so that case takes the ordinary path copying
  runs between edits. First calls with nonempty input also take that path.
- New numbers stay in scratch until validation and allocation succeed.
  From there only infallible writes remain. An integer patch has a null
  data pointer and owns no Python reference. Any changed string or `None`
  uses the existing fragment cleanup. Previously returned bytes are never
  edited, including across a failed call or a reset.

## Reproduce

Use GIL-enabled CPython 3.10–3.15 with its development headers and a C11
compiler. The helpers build into temporary directories on macOS or Linux.
Compile only trusted sources. From this directory run

```sh
python3 -I -B -S -bb -X dev check.py
python3 -I -B -S micro.py /path/to/benchmarks/pipeline/accelerated/native/rows.c
```

`check.py` compares 915 complete replies with sorted `json.dumps` output
and tests malformed rows. It covers every integer from −10,000 to 10,000,
decimal boundaries, random large values, giant invalid integers, failure
after staged edits, mixed-type transitions, clear and retained old replies.

## Local synthetic controls

One macOS arm64 run, median original time divided by median candidate time.
The original source SHA-256 was
`2d19ac38428d860c4005cbb0317197750478818f99ee4e3d9134d4227ccae7cd`.

| Prebuilt tuples | CPython 3.10.22 | 3.13.18 | 3.15.3 |
|---|---:|---:|---:|
| Eight single-digit fields | 2.26× | 2.46× | 2.68× |
| Single digits | 2.84× | 2.75× | 3.07× |
| Three digits | 3.07× | 2.87× | 3.11× |
| Signed 18-digit magnitudes | 2.41× | 2.24× | 2.57× |
| Swapping 9 and 10 | 1.58× | 1.56× | 1.74× |
| Varied widths | 1.63× | 1.59× | 1.78× |
| Fresh equal integers | 2.16× | 1.82× | 2.30× |
| Mixed values | 1.24× | 1.23× | 1.24× |
| Sparse integer changes | 1.19× | 1.12× | 1.13× |

`micro.py` builds both sources with the same options and checks for separate
writer types. Each stream has 32 tuples of 256 fields except the eight-field
case. Sparse edits change one slot per step, with 31 changed slots on wrap.
Each sample starts with a new writer and a full checked pass before timing
repeated `encode` calls over 131,072 field positions. It drops one warmup,
then alternates order for eight paired rounds and prints nanoseconds per
frame. Timed work includes validation and complete reply production.
Compilation, setup, oracle checks, input construction and downstream use
are excluded. These small, cache-friendly loops informed implementation
choices. They give no bound on other workloads. Long unchanged labels
still need copying when one value changes, and changed strings still pay
for the original JSON quoting path.
