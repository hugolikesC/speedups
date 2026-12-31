# Rolling windows can miss every block index

I found no correctness defect by inspection of `native/rect/CO/candidate.rs`. The whole-block range admits the short final block only when fully covered. The cursor scans gaps and tails once. Subtracting two strictly-below counts and prefix sums includes lower ties and excludes upper ties. Empty or reversed bands return zero. The format limits keep even the largest absolute weight sum within 2⁴⁸.

Repeated coverage can repay sorting entire blocks. At n = 4096, the telemetry example has 32,768 rows and 1,024 distinct windows of 512 samples. CO chooses width 512 and requires 18 uses. Only two windows align, covering different blocks once each. No index qualifies. Scans test 524,288 rows even though consecutive windows share 511.

Check all 1,023 transitions for unchanged bounds and both endpoints advancing by one. If they qualify, scan the first window, subtract the outgoing contribution and add the incoming contribution each time. This takes 2,558 row tests and constant extra state. For one-row windows it nearly doubles row tests, so reject those. A late mismatch can waste the validation pass.

Python checks confirmed the counts and sampled rolling answers. I did not run Rust or verify automatic dispatch.
