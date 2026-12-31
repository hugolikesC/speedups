# Growing windows at opposite ends

I found no correctness defect by inspection in `native/span/G/candidate.rs`. Empty scans return the `FORMAT.md` sentinel. When average nonempty length equals the enclosing span, every nonempty interval must fill it. One scan then suffices.

Crossing ranges use disjoint end pieces. At a block boundary the cut stores the preceding block on its left and the following block on its right. Two overlapping power-of-two summaries cover the interior blocks without changing extrema. Prefix differences avoid double counting in sums. Signed 64-bit arithmetic covers the stated limits.

At n = 4096, `worst.py` compares motor startup and shutdown using 512 distinct prefixes and suffixes of lengths 1 through 256. The intervening gap inflates the enclosing span to 32,768 samples. G directly scans 2 × 32,896 = 65,792 values because that falls below three spans. Separately, `native/planner.rs` routes this input to `span_0`.

Check for alternating prefixes and suffixes that never shrink on either side. Extend two running summaries and emit answers in order. This takes 512 sample updates and constant auxiliary space here. Rejecting a late anchor change can waste nearly a full verification pass. Python checks compared these summaries with direct slices. I did not execute Rust.
