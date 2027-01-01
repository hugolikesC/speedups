# A method choice that has to pay for itself on the first call

Three exact matchers behaved differently on [the first 268 jobs](../further/RESULTS.md). The newer [strided scan](../further/solvers/scan_G.go) did well on moderate term lists. The earlier [trie](../solvers/match_BH.go) handled large lists well. The earlier [pair scan](../solvers/match_AE.go) costs less to set up in some cases. Instead of always using the first winner, test whether a decision based on the files and terms is worth its own cost. Every method starts with raw bytes.

## Choose once on known data

Use 24 small decision functions. Each returns one choice for the entire request before doing the search. Check that it is deterministic, does not change inputs and returns a valid index. Reject any failure. Include a simple fixed rule that uses the trie from 256 terms upwards and the strided scan otherwise. Also evaluate always choosing each method. Ties favor the simple rule, then fixed methods in the order strided, trie and pairs, then proposals in source order.

On each of 268 known jobs, measure each decision time for seven shuffled blocks. Repeat in reverse order. Rank by the sum across jobs of the first-pass median cost of deciding plus the earlier first-pass median cost of the method chosen on that input. Freeze the lowest score. These are cost estimates for selection, not observed combined times. The rules do not use timing or saved data at runtime. Publish both passes and the gap to the fastest choice per job with hindsight.

## Run the whole search

Independently prepare 24 [folder designs](transfer), each at four sizes, with selected strings present and others absent. The rules must work directly on the bytes without access to file names, workload names or results. Require each full search to match a separately computed bit matrix. Compare the fixed choice with each of the three fixed matchers, the simple rule and the original Speedfind matcher. Charge for making the decision and doing the work in the same timed call. Run seven shuffled blocks and a second pass with both method and task order reversed. Use one logical Go processor.

| Documents | Bytes each | Terms |
| ---: | ---: | ---: |
| 12 | 512 | 8 |
| 384 | 768 | 64 |
| 16 | 65,536 | 256 |
| 96 | 32,768 | 1,024 |

Divide summed per-job medians for a control by the same total for the choice. Use 1.10× in both passes as the threshold for reporting a gain for a size or across all jobs. Report wins and losses and the minimum individual ratio. The main comparisons are against the original Speedfind matcher and the fastest single fixed method in aggregate. A per-input minimum using hindsight is a lower bound on the observed component medians, not a deployable method. Real process launch and file reads need an additional measurement.
