# Unused pixels change the scan decision

I found no correctness defect by inspection of RECT BD in `native/rect/BD/candidate.rs`. Bins separate every indexed key bound. Reading both endpoints before the corresponding row preserves half-open windows. Skipped gaps cancel in later differences. Clearing low bits brings both Fenwick prefixes to a common boundary, so every block subtracted was covered. Empty windows and reversed bounds retain zero. I checked the Python example without running Rust.

At n = 4096 a scanner requests 256 cumulative brightness thresholds on each of three 128-pixel calibration strips. All 768 requests differ. Their lengths sum to 98,304, exactly three times their span. BD scans 98,304 row positions. At n = 4095 the same strips span eight fewer positions. BD instead traverses 32,761 event slots and feeds 384 pixels to the tree.

For each run, verify identical positions, a common lower bound and consecutive upper bounds starting one above it. Histogram keys within those bounds using widened offsets. After validating the requests, three histograms need 384 pixel reads, 768 bin initializations and 768 prefix steps for counts and signed sums. Keep the existing method for other runs. On two-pixel strips, initializing and accumulating bins could outweigh the saved reads.
