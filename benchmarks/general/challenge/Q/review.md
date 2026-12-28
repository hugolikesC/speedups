# Packed updates for fixed groups

A useful challenge to growing a frequency index is to change the representation of an entire update. Keep one integer with a fixed-width slot for each group total. On the first real change to a code, count its occurrences per group and pack those counts in another integer. Keep at most 256 such columns for this job. Every later change to that code takes one multiplication by the signed change and one addition to update the packed totals.

Let B be the slot base. The packed total is the sum of each group total times its power of B. Distributivity gives the componentwise update exactly. Even a decrease is safe because every resulting total lies between zero and B minus one. Operations on these integers still cost work proportional to their size or more.

To initialize, translate each group and sum the mapped bytes in chunks. With a zero initial value the low 16 bits of `adler32` give the sum modulo 65,521. Limiting each chunk to a maximum possible sum of 65,520 makes this exact. A build without zlib uses ordinary summation.

* Equal image tiles use one packed rounding calculation. For tile size d and rounded numerator x, powers of two need only a shift. Otherwise select a power of two M larger than d times the maximum x. Multiplying x by the ceiling of M/d and shifting down by the exponent of M adds less than 1/d before flooring. This cannot cross the next integer boundary. The slot reserves eight bits above that shift. Unequal lengths use ordinary division.
* Archive slots fit even the sum of all padded sizes. Add 23 per slot and clear the low four bits to include the header and padding. Multiplication by a word containing one in each slot forms the inclusive prefix sums in the low slots. Prepend zero.
* Service filters require binary values. Unpack the counts and sort stably, preserving increasing ID on ties.

## Where it can lose

This applies to fixed groups with additive per-code effects. **Many distinct edits are the strongest counterexample.** The 80 single-use filters scan 491,520 bytes after initialization here. Promoting on the 33rd code scans 196,608 bytes and builds histograms from 6,144 bytes. The challenger pays for 48 more whole-input scans to avoid that build. Their relative costs depend on the runtime. Full ranking output, large integer products and setup for short jobs can also dominate. No elapsed-time advantage follows from these counts.

Run `python3 -B check.py path/to/trial.py` on a trusted copy. It checks every saved reply and type against full recomputation and all three submitted functions, including ties, reversals, repeated assignments, empty groups where permitted, uneven tiles and width boundaries.
