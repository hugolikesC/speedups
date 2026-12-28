# Auditing summaries after byte edits

Run the self-test with Python 3.10+ and the standard library.

```sh
python3 -I -B -S -bb -W error check.py
```

To test an implementation, import `exercise` from `audit.py` and call
`exercise(make)`. The factory takes `(initial, scan, merge)`. Its `value()`
returns the current summary. Its `replace(start, stop, data)` changes the
half-open byte range in the current document and returns the whole updated
summary. A mismatch raises `AssertionError`. A pass returns integer counts.

## What the audit checks

Each edit also runs on a separate `bytearray` by slice assignment. A fresh
whole-document scan supplies the expected result. The audit interleaves
engines, shares one callback pair between two owners, varies when it calls
`value()`, and checks every reply again after releasing all engines.

Three order-sensitive summaries accept arbitrary byte splits.

- One keeps the length, both 48-byte ends, the number of `00 ff` pairs and
  byte sums by position modulo 17. Merging shifts the right columns by the
  left length. Here `None` is the empty identity.
- Another keeps endpoints, the nonzero count, the byte sum and counts of
  `00 ff` and `ff 00`. A join can add one crossing pair in either direction.
  Here `None` means a nonempty run of zeros. Empty data has its own token.
- The third returns up to 96 bytes of the reversed document. Merge puts
  the reversed right piece first and truncates the result.

The first two use unhashable opaque tokens. Their equality is by value.
The audit records forbidden operations during engine calls separately
from its own comparisons. The supplied callbacks are unhashable too.

## Coverage and cost

| Trace | Edits | Bytes in oracle documents |
| --- | ---: | ---: |
| Token tour and boundary edits | 128 | 1,769,477 |
| Growth and shrinkage around powers of two | 111 | 1,703,891 |
| Nonempty zero runs | 103 | 1,614,637 |
| Binary patches | 128 | 1,637,690 |
| Reversed suffix patches | 128 | 1,637,690 |

The first 97 edits cover every interval and replacement among the seven
words of at most two tokens. The patch traces swap two bytes 17 positions
apart outside both visible ends. Both summaries stay equal. Deleting the
last 96 bytes then reveals whether the engine kept that edit.

One pass checks 598 replacements and 613 reads. Reference work includes
8,363,385 document bytes counting the five initial states. Peak document
size is 512 KiB. The verifier retains 1,211 replies and their expectations.
These figures exclude the engine's own scans, merges and storage.

The self-test checks split laws, a rescan engine and a regrouping engine.
It rejects 34 faulty variants on GIL CPython. Two ownership controls and
four last-owner release checks rely on prompt reference counting there.
Weak references cannot establish a space bound or detect every copied
history. Compact summaries can hide some byte differences. The audit
requires no particular split policy, callback count or speed.
