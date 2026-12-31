# Two growing windows at opposite ends

I found no correctness defect by inspection of `native/span/AY/candidate.rs`. I did not run Rust. Every span longer than 32 contains a complete 16-value block. Two runs of the largest fitting power of two cover all complete blocks. The endpoint scans cover any remainder. Overlap preserves extrema, and prefix subtraction counts each value once. A direct scan of an empty span returns the sentinels in `FORMAT.md`.

A technician checks progressively longer startup and shutdown windows in a test recording. At n = 4096, each end grows from one to 512 samples. Every request is distinct, so `native/planner.rs` finds no repeated request to share.

AY counts 230,880 interior visits, exceeding twice the enclosing length of 32,768. Prefix sums and block extrema each read 32,768 values. Short scans and long endpoints read another 31,776. That makes 97,312 input visits before counting table lookups or merges.

During request inspection, check that each window touches an end and widths never decrease on either side. If so, extend two running summaries in request order. Here that reads 1,024 values for 1,024 answers. A final interior request could force fallback after almost every request paid for the extra checks.
