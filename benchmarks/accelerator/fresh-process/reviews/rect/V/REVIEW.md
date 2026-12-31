# BP on consecutive reporting intervals

I found no correctness defect by inspecting `native/rect/BP/candidate.rs`. I did not run Rust. Subtracting strict prefix totals implements the half-open key interval. Lower counts project both position endpoints. Reflecting the complementary endpoints preserves membership when upper rows reverse. Boundaries in the same gap between keys share a partition result, avoiding repeated scans.

Eight sensors report four times per second. At n = 4,096 the export contains 32,768 rows and 1,024 full-window requests for successive seconds. Every internal boundary appears twice. With no missing seconds, each split settles only the median boundary and its copy. Every projected window remains full. Nine partition levels halve the blocks down to two seconds each, visiting 294,912 rows. The 512 remaining blocks each have two cuts, plus one extra at each outer edge. Scanning 1,026 cuts over 64 rows adds 65,664 visits. These source-level counts exclude copying and sorting.

Verify that every request covers the full input and that key intervals are consecutive unit bins in output order. Then subtract the first lower bound in widened arithmetic, skip out-of-range indices and accumulate counts and weights in one pass. Here that requires 1,024 request checks and 32,768 row visits. A mismatched final interval adds validation work before fallback.
