# Checking links to section summaries

I found no correctness defect by inspection of `native/reach/BJ/candidate.rs`. I did not run Rust. BJ handles self queries directly and skips regions unreachable from the remaining sources. Tarjan emits strongly connected components sink first. Each component root reaches every component completed in its DFS subtree. Extending this interval through touching child intervals preserves reachability. Reachable minima reject lower targets. For unresolved pairs, topological unions propagate the smaller endpoint set. Omitted words represent endpoints that cannot yet contribute.

In `worst.py` a catalog links to 820 summaries for 4,096 manual pages. Every page links first to its summary, then to up to three later pages. Visiting the catalog first gives it component ID 820, between summaries and pages. No page reaches the catalog. This gap keeps every requested summary below its page’s guaranteed interval. All 820 page queries remain unresolved. With equal endpoint counts BJ propagates targets, giving each page 13 words. The 12,282 edges between pages alone require 159,666 word unions.

A safe preliminary test accepts the batch if every request is reflexive or names its source’s first neighbor. Here 821 neighbor checks suffice. A last-request miss would add almost a full pass before ordinary processing. These counts exclude file handling.
