# The fewest failed checks can still inspect the largest rosters

A snapshot is ready when every current part passes its own test. One failed version settles all snapshots during its lifetime. Searching backwards for the oldest active failure minimizes the number of failing versions needed to settle the false snapshots. The cost of discovering each failure can vary sharply. A roster check builds a set from every integer in the roster, even when just two entries would suffice to establish a conflict.

## An overlap that makes the choice matter

Start with two valid singleton rosters. Repeat the six whole-slot replacements below. Each new version has fresh synthetic integers. Each invalid pair repeats one integer. The long roster contains L entries with the first integer repeated at the end.

| Edit in cycle | Slot | New content | False snapshots covered within cycle |
| --- | --- | --- | --- |
| 1 | B | Invalid pair | 1 and 2 |
| 2 | A | Long invalid roster | 2 and 3 |
| 3 | B | Another invalid pair | 3 and 4 |
| 4 | A | Invalid pair | 4 and 5 |
| 5 | B | Valid singleton | None |
| 6 | A | Valid singleton | None |

Both slots pass again after edit 6. The reverse scan first uses the failure at edit 4 to settle snapshots 4 and 5. At snapshot 3 it chooses the long roster from edit 2 because it started earlier than the pair from edit 3. It still needs the pair from edit 1 for snapshot 1. The three short pairs alone also cover all five false snapshots.

Each failure covers at most two snapshots, so any cover requires at least three failures per cycle. In the model of independent unknown pass bits, both versions at each ready snapshot also require validation. With C cycles the reverse scan achieves the minimum of 3C failures and 2(C + 1) passes. Its set constructors consume C(L + 6) + 2 integers. The original deferred dictionary skips the long roster because it is superseded before B is fixed. It uses the same number of tests and consumes 8C + 2 integers. The ratio grows without bound with L, even though every test in either certificate is necessary for that choice of witnesses.

## A possible alternative

The audit includes an independent two-pass procedure. It splits versions by the mean part length over the whole batch. First, record each short failure as a range from its creation up to but excluding its replacement. Increment a counter at the start and decrement it at the end. A prefix sum gives the number of known failures at each snapshot. Another prefix count records how many snapshots remain unsettled before each position.

A long version can be skipped if the unsettled counts at its two endpoints agree. Every snapshot it could affect is already false. Test all other long versions and add each failing range to the same counters. A final prefix sum gives readiness everywhere. Overlap between the newly found failures can cause extra checks, but it cannot change an earlier skip decision. The construction uses linear bookkeeping time and space in the number of slots and edits, excluding the validations. It requires a complete history and pure checks.

This approach could also help a batch of independent drawing layers where a short malformed annotation can invalidate several revisions of a large geometry layer. Length needs to predict validation cost. It can be a poor guide for checks that stop on the first bad element.

## Observations and limits

The table counts roster entries submitted to set construction over eight cycles, using 4,096 entries per long version. Undo order starts from the last state and restores each displaced version in reverse sequence. Every version and every lifetime length stays the same.

| Method | Original order | Undo order | Checks in each order |
| --- | ---: | ---: | ---: |
| Direct rescan | 65,610 | 65,610 | 66 |
| Deferred dictionary | 66 | 32,818 | 42 |
| Reverse interval cover | 32,818 | 66 | 42 |
| Two passes by length | 66 | 66 | 42 |

On the original ordering the largest set in the reverse scan holds 4,095 distinct integers. The largest set in the two-pass method holds one. The counts exclude input construction, sorting, range bookkeeping, allocation and release. They provide no elapsed-time comparison.

A counterexample to grouping by length is a four-entry failure that survives 128 edits of another slot. The reverse scan uses one check of four entries. The two-pass approach tests the initial singleton and all its replacements before testing the failure, for 130 checks of 133 entries in total. A useful choice of strategy depends on both cost variation and how long the first discovered failure persists.

## Verification

Run `python3 -B audit.py trial.py improved.py` with the two modules in that order. The audit independently recomputes readiness, checking roster duplicates by sorting and testing neighbours. It compares the entire tuple, Boolean types and retained results for direct evaluation, the reverse implementation, the deferred dictionary and the two-pass procedure. Separate counter runs supply the same predicates to the algorithms through their test arguments.

The 12,479 jobs passed. They include all 12,440 three-slot pass/fail histories through four edits, empty collections, all ASCII characters, the short-text dispatch boundary, signed audio limits and a long rewind over repeated overwrites. Reversing edits must reverse the readiness tuple. Duplicating each edit must duplicate its corresponding answer. The overlap tests also cover lengths 8, 64 and 512. These finite checks leave other histories untested.
