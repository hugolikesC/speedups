# Growing windows at opposite ends of a recording

I inspected `native/span/AE/candidate.rs` without running Rust and found
no correctness defect. The sweep answers long queries at their last
complete block. Each forward link replaces a popped minimum with a
smaller one before the right boundary. Starting at the first complete
block therefore preserves the minimum. Complement reverses signed
order for maxima. Prefix differences and the two disjoint fringes give
the sum. Empty scans use the sentinels in `FORMAT.md`.

A machine monitor alternates between startup and shutdown windows of
lengths 1 through 256. With 4,096 frames there are 32,768 readings.
Each anchored window of length L at least 32 contributes floor(L / 16)
complete blocks. Together they contribute 3,840 visits. The untouched
middle raises twice the covered span to 4,096 blocks, so AE scans
65,792 values directly. The separate rule in `native/planner.rs` also
selects `span_0` for this batch. At 127 frames the same window lengths
trigger AE's sweep instead.

Check whether all requests extend a prefix or suffix in nondecreasing
length within each stream. Maintain separate running extrema and sums,
emitting answers in request order. Here this needs 512 input visits
plus 512 request checks. A final interior window can invalidate the
shortcut after a full validation pass.
