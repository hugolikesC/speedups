# A failed slot can rule out repeated booking searches

A booking request asks for the first run of L slots with enough capacity. The implementation watches a failing slot in each earlier candidate window and every slot of a winning window. Keeping old registrations is safe for correctness, but a recovered slot can trigger another search long after the original winner has disappeared.

## A history with no further answer changes

Take 3L slots and eight requests for groups of sizes one through eight. Each request allows all 2L + 1 possible starts. Give the first 2L slots zero capacity and the last L slots capacity eight. The only winning start is 2L. With zero-based indexing the initial search finds failures at L − 1 and 2L − 1, then tests the L winning slots.

Drop capacity at 2L to zero. Every answer becomes absent. Now take each offset d from L/2 through L − 1 for even L. Lower slot i = 2L + d to zero and immediately restore it to eight. Each restoration still reaches every row through the old winner's registrations. The first window tested ends at i. Searching backward reaches the known failure at 2L after d + 1 probes. That failure rules out every remaining start.

These restorations alone cost a quadratic number of slot probes per row as L grows. They never change a reply. The following counts include initialization and all searches in this history.

| L | Submitted search reads | With a remembered failure | Searches skipped |
| --- | ---: | ---: | ---: |
| 8 | 288 | 80 | 32 |
| 16 | 944 | 144 | 64 |
| 32 | 3,408 | 272 | 128 |
| 64 | 12,944 | 528 | 256 |

A separate diagnostic passes a list subclass to the booking routine and counts indexed reads. It deducts the one old-value read per edit. The comparison uses the same search helper on both sides. The check also verifies the counts analytically. Each row initially costs L + 2 reads. The difference is the sum of d + 1 over the tested offsets for each row. These counts omit set operations, branch tests, output construction and storage. They give no elapsed-time comparison.

## One extra index per row

The guarded variant remembers the slot that most recently invalidated a winning window. That slot was already watched. Clear the remembered index as soon as the slot meets the group's threshold again, even when a newer winner starts earlier. All other edits leave this evidence intact. The proof depends on keeping that watch active.

When slot i recovers, any newly available window must contain i. For a request over the half-open interval from a to b, its possible starts run from p = max(a, i − L + 1) through q = min(b − L, i). Every such window includes each slot w satisfying q ≤ w < p + L. If the remembered failure lies there, the search can be skipped. The same watched slot still rules out those starts until its own recovery. A later search then uses the current capacities, including edits made during the skipped searches.

This test helps near an endpoint of the allowed range. In the interior, all L starts containing i may be possible. Their windows share only i, which has just recovered. The extra test then has no benefit. The variant still traverses stale watch sets and can still need a full search on recovery. A similar check could help a display that reports the earliest uninterrupted stretch of acceptable audio samples after quality flags are revised.

## Verification

Run `python3 -B audit.py trial.py improved.py` with the reviewed source files as the two arguments. The independent reference enumerates booking starts, packs captions from explicit sums of word widths and computes parcel arrivals from departure and all opening-time lower bounds. Every check compares exact nested types, row order, all frames including equal writes, and final cells. Retained replies are checked again across calls.

The audit covers every four-slot binary initial table followed by every three-flip history, all subranges with durations up to one beyond their lengths, and a longer multilevel history. It also exercises recovery after edits to a blocked tail and recovery while an earlier window wins. Caption cases vary repeated word positions, limits, interpolation points and changes to a second word. Parcel cases enumerate terminating three-leg networks and every legal single reroute with restoration, including equivalent tails. Separate limits cover empty displays, large integers and small exact binary fractions.

Both main methods matched the reference on 1,265 jobs and 8,921 frames each. The guarded variant matched on all booking jobs. Its use of the submitted search helper isolates the extra test. The independent reference shares no search code with either method. These finite checks do not establish correctness for every history.
