# Overlapping transform requests

**Useful for batches with expensive shared work and large gaps.** A slice
must agree with the same region of the larger transform. Threshold events
need one sample of left context. A parser that resets at each requested
start would need a different treatment.

The strongest counterexample is a cheap built-in operating on short,
disjoint fields. Both generated text jobs contain 256 distinct windows and
zero overlap. Sorting and indexing save no uppercase operations. The
competitor skips that planning, uppercasing a compact source once or
converting separate slices when the source is large.

For other jobs it sorts distinct requests, allowing small gaps for
byte operations. RGB uses three byte translations interleaved into one
buffer. Thresholding maps bytes to zero or one, shifts the packed integer
by one byte and selects high samples with a low predecessor. CSV uses
decimal strings and one ASCII encoding per strip. Cumulative lengths also
support arbitrary byte codebooks.

| Seed 1 | Requested union | Source positions included | Returned bytes or indices |
|---|---:|---:|---:|
| RGB | 2317 | 2317 | 119118 |
| CSV | 399 | 399 | 61049 |
| Crossings | 630 | 633 | 1884 |
| Text | 4186 | 8192 | 4186 |

Source coverage alone omits repeated channel passes, temporary buffers,
ordering and output copies. The RGB and CSV cases leave substantial
output work even after eliminating redundant conversions. The competing
method can also lose on scattered small requests because it builds tables
and may process gaps. These counts establish no elapsed-time advantage.

Run `python3 -B check.py /path/to/trial.py` to compare complete ordered
answers and exact types for seeds 1 and 2 and additional boundary cases.
