# Reusing rejection evidence

A violation is useful when one rule can settle the whole answer, the rule can be tested again cheaply, and callers only see the Boolean decision. This fits log filtering, clipping and capacity checks. It does not preserve the identity of the first failed rule.

The challenger indexes two candidate rules by the complete source ID. A new violation goes into reserve if a primary rule already exists. A confirmed reserve hit promotes it. A single unusual record therefore leaves the usual candidate in place. Every rejection is verified against the current item. Missing both candidates falls back to an exact scan. If six of the first eight demand vectors pass, the rest use `all(map(le, ...))`.

For points there is also a positive certificate. With all offsets c nonnegative, compute the minimum of `c*c // (a*a + b*b)` over nonzero normals. Points with squared distance at most this value satisfy every plane by Cauchy–Schwarz. Zero normals with nonnegative offsets are harmless. A negative offset disables the shortcut. All arithmetic is integral.

**Failure case.** Two sources numbered 0 and 128 alternate violations at zero-based columns 30 and 31 of 32. The submitted table continually overwrites one slot. Across the 128 rows in `check.py`, it requires 4,032 scan comparisons plus 127 wrong predictions. Exact keys require 63 initial scan comparisons and 126 confirmed predictions. These counts exclude indexing and allocation.

The strongest limit is lack of repeated evidence. On passing or rapidly changing traffic, two candidate tests and dictionary lookups can add work to full scans. Short samples can also miss phase changes. Exact keys require space proportional to the number of rejecting sources, compared with the submitted fixed table. The disk calculation adds a pass over the planes and helps only on certified interior points. No elapsed-time conclusion follows from the comparison counts.

Run `python3 -B check.py /path/to/trial.py` from this directory to compare all ordered replies with an independent full scan.
