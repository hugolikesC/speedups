# Weekly reports with one temperature band

I found no defect in `native/rect/BW/candidate.rs` by inspection. I checked the arithmetic on a Python endpoint grid without running Rust. BW skips empty slices and reversed or equal bounds. With ordered bounds, the width fits in u32. Adding 2³² to any key below the lower bound puts it above every signed upper bound, so its wrapped distance fails the comparison. Other distances compare exactly. The zero or minus-one mask preserves signed weights on hits. Counts fit u32 and absolute sums cannot exceed 2⁴⁸ under the study limits.

BW scans short slices without building an index. Each example report counts readings near freezing and sums their net power over seven days. At 4,096 samples per day, all 1,024 requests differ. BW alone visits 28,672 rows per report, or 29,360,128 overall. For this input `native/planner.rs` selects `rect_2`.

For one verified key band and overlapping windows with nondecreasing endpoints, subtract outgoing hits and add incoming hits. This takes 28,672 initial visits plus 4,096 removals and 4,096 additions, totaling 36,864. Python checks matched prefix totals on every window. A late band change can force a full validation pass before fallback. With little overlap, updating both ends can visit more rows than rescanning.
