# Seven-day patterns in a duty log

I found no correctness defect by inspection of `native/text/BH/candidate.rs`. I did not execute Rust. For length m the last legal start is r minus m. Sweeping these start ranges lets overlapping requests for one word share counts. Shift-And carries matching prefixes between adjacent segments of a sweep and resets across gaps. Two-byte keys are exact. Longer indexed words get full comparisons to reject collisions.

A duty log alternates two days off and two on. At n equal to 4,096 the 128 distinct seven-day patterns each cover 32,768 bytes. Their 4,193,536 possible starts exceed the two-byte index threshold of 786,432. Even the rarest pair occurs 8,191 times, above the anchor limit of 4,096. BH builds the index and then performs 4,194,304 Shift-And byte updates. This count concerns BH alone. I could not establish its planner mapping from the reviewed files.

For many seven-byte binary words sharing a window, verify the query alphabet and use a rolling seven-bit histogram. Reset the valid run on other bytes. Increment a bin after each complete week, including overlaps. Here that takes 32,768 byte updates and 32,762 increments, plus query decoding. With one word per window, histogram maintenance adds work without sharing a scan.
