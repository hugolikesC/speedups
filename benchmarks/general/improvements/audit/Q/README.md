# When different table edits produce the same ranking

The proposed byte filter reuses the frequency of each edited code across immutable groups. Its packed integer holds all group totals, so a single arithmetic update can affect many groups. One remaining cost is rebuilding a complete answer after each effective edit. A service ranking can recur even if the table has never returned to an earlier version.

## An adversarial edit sequence

Imagine switching a report from counting job arrivals to counting completions. A completed job contributes one of each. Moving a setting from one code to its partner takes two edits. Both intermediate and final answers must be retained.

The test has 64 groups and 64 pairs of codes. Each group contains each paired code c times, where c varies from one to four by group. It also has 64 × (4 − c) records of a fixed selected code. Initially one code per pair is selected. All groups therefore score 256 and tie in ID order. Turning off a code gives each group 256 − c, changing the order. Turning on its partner restores all scores. The stream visits 129 distinct tables but only two total vectors.

The audit also assigns the same codes brightness values 0 and 255, then separately record sizes 1 and 17. The respective pairs of edits restore every tile sum and every block size. For each of the three applications the implementation retained 129 separate reply objects with only two distinct values. The archive check for an unchanged aligned result compares with the immediately preceding reply, while these replies recur two steps apart.

## Test a small cache before formatting

The audit models a two-entry cache keyed by the exact vector of totals within one call. A production version could compare the existing packed integer before decoding. With fixed group sizes and operation, an equal word determines the same full answer. The cache can return that immutable answer and still append one history entry per edit. It must continue to update the live table, since different settings that give equal totals can react differently to the next edit.

A control appends one occurrence of each replacement code to a single group. These 64 extra bytes in 26,624 make all 129 replies distinct. After each complete swap that group's score increases by one. Other groups still alternate, distinguishing the two phases.

For services, a second model also tries to repair a cached ranking when exactly one score differs. It removes the old pair and uses binary search to insert the new pair by decreasing score and increasing ID. The unchanged pairs retain their correct relative order. If neither recent ranking qualifies, the model sorts the full set. A second drifting group tests this fallback.

| Groups with extra records | Distinct replies | Proposal retained pairs | Full sorts with exact cache | Full sorts with repair | Single replacements | Retained pairs with repair |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 2 | 8,256 | 2 | 2 | 0 | 128 |
| 1 | 129 | 8,256 | 129 | 2 | 127 | 255 |
| 2 | 129 | 8,256 | 129 | 129 | 0 | 8,256 |

Pair counts measure distinct live pair objects in the complete history. They exclude temporary allocations and tuple slots. With one drifting group the repair model still builds 129 ranking tuples containing 8,256 pair references. Checking two vectors, copying an order and inserting a pair can each cost linear work in the group count. Dense changes or a longer recurrence period can add checks without saving any sorting. These models use full input recomputation to isolate formatting decisions. They provide work counts only.

This behavior can also occur in inventory reports when changing from counting shipments to counting receipts. A warehouse with shipments still in transit can break equality across an otherwise balanced network.

## Reproduce the checks

Run `python3 -B audit.py TRIAL_FILE IMPROVED_FILE` with the two reviewed modules on Python 3.10 or later. The independent reference maps every raw record after every assignment, rounds by quotient and remainder, pads each block from its end offset and ranks services by an explicit two-part key. The audit compares full values, types and order with both implementations. It checks saved replies again after later calls.

The checks cover all ordered pairs of groups up to length two over two codes, excluding empty image tiles. They exercise every pair of assignments at each two-level starting combination. Additional tests cover rounding boundaries, 64 and 65 archive blocks, empty inputs, long binary groups and count widths. A full 256-code walk and undo crosses the filtering thresholds. The audit checks prefixes and verifies that permuting the alphabet while reversing each group's records preserves every reply.

All 586 jobs and 37,335 replies per implementation agreed. The tests are finite and synthetic. They do not establish correctness for every possible group size or the frequency of repeated rankings in deployed systems.
