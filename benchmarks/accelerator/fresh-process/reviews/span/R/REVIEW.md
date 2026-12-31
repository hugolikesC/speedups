# A short burst can trigger a full index

I found no correctness defect by inspection of `native/span/BO/candidate.rs`. On monotone runs the sweep scans each covered chunk once. A newer chunk can displace a weaker extremum because it expires no earlier. Spans longer than 32 contain a complete aligned block. The index can overlap blocks and end scans for extrema because separate prefix differences sum each value once. Empty scans use the sentinel in `FORMAT.md`.

At size 4,096, each of 32 consecutive alarms gets 32 windows with radii from 90 through 121 seconds. Adjacent windows nest strictly, even between alarms. Neither sweep direction gets overlap credit. The 1,024 distinct windows span 216,064 positions counting repetitions. Both budgets exceed 196,608 at request 933. BO indexes all 32,768 readings. Prefix construction, block scans and end scans each visit 32,768 values, totaling 98,304 before counting table operations.

For concentrated requests, check whether every span crosses one cut. Scan outward from that cut, saving running statistics on each side. Here 273 readings and 1,024 pairwise combinations suffice. On wide monotone runs, storing both arrays can waste space and writes. The Python checks compare this alternative with direct scans. Rust was neither compiled nor timed.
