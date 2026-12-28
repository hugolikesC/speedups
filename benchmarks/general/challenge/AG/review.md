# Challenge to incremental view refresh

The submitted reverse index has a plausible transfer case for many pure
views over a small mutable table with sparse edits. An opaque view can
register dependencies through its reads. **A high-fan-out edit need not
force full reevaluation.** If successive edits touch just one record,
returning to an earlier value restores the entire earlier table state.

The competing implementation specializes the update work.

* Basket lines have distinct IDs, including duplicate purchases. Price
  changes redirect those lines to their new promotion. For a promotion
  used by many lines, restore its discounts once to obtain a base vector,
  then deduct each line's individually rounded discount. Within a run of
  changes to that slot, map rule values to immutable snapshots. Any actual
  change elsewhere invalidates reuse.
* Keypad paths record their exact transition slots. The prefix through
  the first affected lookup is known, so replay starts with the new state
  and the remaining keys. Older registrations are checked against the
  current path. Stale registrations can still cost work.
* Grid changes add the elevation difference times each nonzero weight to
  stored integer numerators. Rounding only the resulting values avoids
  drift. Width changes rebuild the mapping.

In the storewide case, 121 requested snapshots had only 37 and 38 distinct
promotion states for seeds 1 and 2. After initial pricing, the competitor
needs 36 and 37 distinct discount applications respectively, plus one
base restoration, lookups and history assembly. No future edits are read.
This benefit disappears with unique rates or intervening changes.

All methods matched direct evaluation on 302 complete typed histories.
The specialized indexes cost setup and storage. Repeated width changes
rebuild every coefficient, and a frequently edited first transition can
leave almost an entire path to replay. Direct rebuilding can be preferable
there. The general index remains more portable to unfamiliar computations.
These are work and correctness observations, without elapsed-time claims.

Run `python3 -B check.py /path/to/trial.py` from this directory.
