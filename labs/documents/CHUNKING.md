# Choosing UTF-8 chunk boundaries

[chunking.py](chunking.py) provides three deterministic iterators. Use integer
byte counts with `1 <= minimum <= target <= maximum` and `maximum >= 4`.
The target adjusts cut frequency. Actual chunk lengths depend on the text.

| Iterator | Cut selection | Trade-off |
|---|---|---|
| `split_fixed(data, maximum)` | Take the longest prefix that fits. | Low overhead for fixed-width edits. An insertion can shift every later cut. |
| `split_cdc(data, minimum, target, maximum)` | Test a Gear fingerprint at every eligible byte. | Dense candidates can restore alignment after edits. The Python loop adds work per byte. |
| `split_anchor(data, minimum, target, maximum)` | Search projected bytes with `bytes.find` and test a CRC32 at sparse candidates. | Skips many fingerprint tests. Text with no candidates produces fixed cuts. |

## Selection rules

Let `s = target - minimum + 1`. Start testing at length `minimum` and take
the first accepted position, falling back to the hard cap or end of input.

* **Gear** starts each chunk at zero and updates
  `h = (2*h + table[byte]) mod 2**64`. The table uses the first eight
  big-endian bytes of SHA-256 over `b"utf8-gear-v1"` and the single byte.
  Contributions vanish after 64 shifts, so the first test needs at most
  63 preceding bytes. Accept below `2**64 // (2*s)` before the target and
  below `(3 * 2**64) // s` from the target onward.
* **Anchor** searches for consecutive bytes with low two bits `2, 0, 3`.
  The pattern has probability 1/64 under independent uniform bytes. Pages
  overlap by two bytes to retain crossing matches. For each candidate,
  CRC32 covers up to 64 original bytes ending there, possibly crossing an
  earlier chunk boundary. The two thresholds are `(32 * 2**32) // s` and
  `(192 * 2**32) // s`.

Candidate density matters. In repeated ASCII `bds` every third byte is an
anchor candidate. Changing each byte by a multiple of four can keep that
density while defeating exact reuse. In a run of `a` there are no candidates.
Both content-defined methods can hit the cap repeatedly. Neither guarantees
resynchronization.

Anchor can skip a repeated search when the minimum is at least 64 and
the preceding cut required no backward adjustment. Every tested CRC window
then lies inside the emitted bytes. The splitter checks for exact consecutive
copies and also remembers up to three full-size blocks when they fit within
128 KiB. A cut that moved backward may depend on bytes beyond the block,
so it cannot populate either shortcut. The fingerprints choose cuts only.
Reuse depends on exact byte equality.

## Exactness and checks

A selected cut inside a UTF-8 scalar advances to its end when it fits.
Otherwise the hard cap retreats by at most three bytes. This always leaves
room for one scalar. A final chunk can be shorter than the minimum. Each
nonempty slice starts at the previous end and is validated before yielding.
Joining the slices restores every byte, including line endings. Empty input
yields nothing. Malformed UTF-8 raises `UnicodeDecodeError` during iteration,
possibly after a valid prefix.

A displayed character may span multiple scalars. Before reusing independent
results, check that applying the operation to each slice and joining the
outputs gives the same result as processing the entire input.

Run from `documents/` with Python 3.10 or newer.

~~~sh
python3 -B test_chunking.py
python3 -B bench.py --split
~~~

The checks compare all three algorithms against simple reference scans,
exercise page seams and malformed input, and count matching suffix bytes
after a reproducible insertion.
