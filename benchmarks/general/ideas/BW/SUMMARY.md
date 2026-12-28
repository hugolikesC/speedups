# Ordering short-circuit checks by their first matches

A form validator needs to know whether any required field is missing. Suppose four address fields go missing together. Ranking checks by how often each field is absent can put all four near the front. If the first catches every incomplete address, the next three delay checks for other problems. Counting only the first match on each form gives the address group credit once.

This works when the answer is whether any one rule in a fixed list matches the record. Each rule must be safe to evaluate on its own, have no side effects and return a result for every valid record. Outcomes can be correlated. Reordering preserves the answers and their input order. It can change which error appears first, so a validator that reports the first missing field needs a different approach.

## Learning from one pass

The direct method calls a built-in operation once per row with the entire rule list. During warm-up, the scheduler divides the list into consecutive blocks. It calls the same operation on each block in order until a match occurs. It records one win for that block and keeps the row's answer. A row with no match gives no block a win. This collects evidence without repeating a row or examining rules beyond the first match.

The scheduler sorts blocks by decreasing wins per rule, keeping ties in their original order. This accounts for the cost of passing over a long block. If the order changes, the scheduler processes a second sample in the original order to evaluate the proposal.

Suppose a block moves from position 80 to position 16, counting the rules that precede it. On any sampled row where that block won, its internal match remains at the same offset. The search saves at least 64 rule visits. Another block could end the search sooner. For a block moving later, the same subtraction gives a negative lower bound. A complete miss saves zero.

Adding these bounds gives a minimum saving on the observed rows. Sorting by wins per rule maximizes that bound on the training sample. The scheduler projects the second sample's average bound over the remaining rows and compares it with allowances for setup and extra calls. If the plan passes, it copies the reordered blocks into one tuple and discards the counters. Later rows use one call each and no ranking updates.

## What the counts show

In `experiment.py`, these tests use 1,088 rows and 128 rules each. The scheduler uses 16 blocks of eight rules and two samples of 32 rows. These runs set both cost allowances to zero. In each 32-row cycle of the form test, four fields fail together on 14 rows. The direct scan visits 113,628 rules. The scheduler visits 31,196 and makes 776 calls beyond the baseline of 1,088. Ranking by all matching blocks on the first 32 rows takes 41,236 visits and 480 extra calls.

For prefix routing, visits fall from 119,578 to 45,850 with 828 extra calls. For substring matching, they fall from 113,628 to 29,148 with 776 extra calls. The checks compare complete answers. A separate scalar scan counts logical rule visits. These counts leave open the cost of a Python call relative to a cheap built-in comparison.

A change immediately after validation can defeat the projection. When subsequent rows all fail at the first field in the original order, the direct scan uses 7,708 visits across 1,088 rows. Reordering uses 32,284 visits and 776 extra calls.

## Rechecking a rule by source

For interleaved events, `trial.py` stores the last successful rule for each source and tests it again on the current event. A miss triggers a search. On the 48th miss in the first 64 events, it switches to indexed search. The three programs flag watched codes in parcel manifests, find machines with the capabilities needed for production orders and compare noisy print marks with reference images. An adverse case draws a fresh reference for every scan. The table costs one entry per successful source and can waste work when matches keep changing.
