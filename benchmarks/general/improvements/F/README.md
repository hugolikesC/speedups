# First crossings after edits that shift a whole suffix

An edit to an early receipt changes every later balance by exactly the same
amount. A request far above the early balances can often use the old search
index unchanged. Subtract the shift from the requested level, search the
old index and add the shift back to the result. The essential check is
whether an earlier row could win in **either** coordinate system.

The same argument works for other running totals. For example, an audio
editor can locate a sample in a sequence of clips after replacing a clip
with one of a different duration. A meter with signed adjustments can
locate the first reading that crosses a limit even when readings fall.

## Contract

`improved(payload)` consumes an application name, immutable initial sequence
and ordered events. A pair replaces a zero-based row. An integer asks for
the earliest score greater than or equal to that integer. Each reply is a
plain tuple or `None` on a miss. The outer tuple contains replies in order.
The operations are online and no index survives the call.

* For `stock` a row holds time, received units and reserved units. Start at
  zero and accumulate receipts less reservations. Return index, time and
  current balance at the crossing.
* For `wrap` use printable ASCII bytes and tabs, four-column tab stops,
  64-column fragments and at least one fragment per line. Display requests
  start at one. Return source index, zero-based fragment and its bytes.
* For `host` a row holds name, capacity and usage. Check each host
  independently. Return index, name and spare capacity after subtracting
  the request. Queries leave the hosts unchanged.

Positions are fixed. The input sequence supports constant-time indexing.
A sparse dictionary keeps replacements, including edits past the searched
prefix. Even a score-preserving edit can change a name, timestamp or text.

## Two tests for a translated search

Extend the measured prefix only to the first hit, or to the end for a miss.
Let P be its nondecreasing array of running maxima, with no artificial
initial zero. Between repairs the guide uses fixed coordinates. New entries
use the same coordinates by subtracting the current tail offset from the
actual balance. The running total used to extend the guide already has that
offset removed.

Let R be the rightmost measured row edited with a nonzero change. Every
score from R onward is its guide-coordinate score plus the same offset D.
Maintain an upper bound C on current scores strictly before R. For target T
the search in the translated tail is valid if both tests hold.

1. T exceeds C. No earlier row qualifies now.
2. T minus D exceeds P at R minus one. No earlier guide score can hide the
   first qualifying row in the translated suffix.

An empty earlier range passes both tests. Search for the first P at least
T minus D. At this first crossing the underlying score equals P, since a
smaller score would make the preceding maximum qualify too. Thus ties pick
the earliest row. A hit returns P plus D. If the measured maximum falls
short, continue scanning from the measured end. A fully scanned miss needs
only the bounds and the last maximum.

For example, increments of 8, −6 and 5 give balances 8, 2 and 7. Change
the middle increment to −3. The new balances are 8, 5 and 10. For target 9,
subtracting 3 gives 6, which incorrectly selects the first row in the old
index. The second test rejects this lookup. Conversely, a negative edit
can make a translated target too high to notice an unchanged early hit.
That is why the first test is also necessary.

Updating the bounds takes constant arithmetic work. If the edit moves R
right, the newly included earlier region had the previous uniform offset.
Take the larger of C and the old guide peak before the new R plus that
offset. An edit at R leaves C alone. An edit strictly before R can raise C
by at most its positive change. An edit at zero shifts every earlier score,
so its signed change applies exactly to the bound. Then adjust D.

If translation fails, a request reaching its target before the leftmost
edit can still use that unchanged prefix. Positive line heights also give
the exact start of row R from its end and current height. Otherwise rebuild
maxima from the front in the tail's coordinates. Once the rebuilt maximum
equals the old one and every remaining score has the uniform shift, all
subsequent maxima agree by induction. Stop there and keep the suffix.

## Independent scores and wrapped text

For hosts, keep the old prefix maxima as upper bounds except for rows
raised above their own bounds. Store the earliest possible exception and
the largest raised value. Both may be conservative after another edit.
The first possible hit is the earlier of the binary search result and
that exception, considering the exception only if its upper bound reaches
the target. Every row before this candidate is too small. Verify the
candidate against current data. On failure restart there, retaining any
earlier exceptions. This avoids rewriting a long run of equal maxima for
a raise that no request needs.

Each tab adds zero to three bytes. If raw length and raw length plus three
per tab give the same height, the exact height is known before expansion.
Any line of at most 16 bytes fits in one fragment. Expand uncertain lines
when measuring them, and other tabbed lines only when selected in this
phase. Save displayed text so repeated fragment requests need no new scan.
A replacement invalidates that entry even if its height stays constant.

## Repair budget and cost

Let M be the largest prefix needed by any direct search, with a miss
requiring all rows. Charge each cumulative repair its number of rewritten
maxima. Start another repair only if prior charges are below the current
prefix length. Total repair work is then at most twice M. Host rewinds
charge the discarded suffix and stop before total discards exceed the
current length. Once a necessary repair would exceed the policy, switch
permanently to exact aligned blocks built on demand.

Each complete power-of-two block stores a nonempty peak and a net change.
Joining consecutive blocks adds their changes and takes the larger of the
left peak and the left change plus the right peak. Independent scores carry
zero change. Try block sizes from largest to smallest, skipping only a
complete block whose peak is below the remaining target. The current
position is aligned at every step. This constructs the longest failing
prefix. Appending rows builds fewer than twice as many nodes as leaves,
and an edit changes at most one node per level.

Under unit-cost integer arithmetic and expected constant dictionary access,
the initial strategy costs O(M + edits + queries × log(M + 2)) including
repairs. With fallback, the bound is O(M + (edits + queries) × log(M + 2)).
Add the bytes of measured text versions and output construction. Storage
including release is linear in M, distinct edited positions, retained
expanded bytes and replies. The fallback can revisit measured rows and
expand previously deferred text.

## Comparison and checks

The record-high method indexes only strict records and can rewind after
an edit. The independent demand-driven monotone bounds method caches
expanded lines, uses square-root pages for inventory and repairs rising
host bounds. This implementation borrows their prefix search, delayed
measurement and verification ideas. It uses ordinary binary search and a
segment tree. The extra opportunity is to leave even the affected guide
entries untouched when the query proves they cannot matter.

Run `check.py` with the reviewed original and rival modules as its two
arguments. It compares every nested value and type with direct scanning,
including the fixed-block and record-high methods. Seeds 1 and 2, small
enumerations, signed arithmetic, equal scores, content changes, tab stops,
random histories and repeated repair pressure are included.

The last three constructed checks each start with a miss over 512 rows.
Each of 32 edits is followed by another miss and a deep hit. All three
build 512 guide entries, perform 32 hit searches and need no guide repairs.
The following counts follow from those inputs and the algorithms.

| Case | Work avoided | Comparison |
| --- | --- | --- |
| Inventory with row 1 alternating between 1 and 2 | No local score rebuilds after the first 512 scores | Square-root pages build 512 + 32 × 22 = 1,216 local scores and inspect 65 × 24 = 1,560 page summaries |
| Text with row 1 alternating between one and two fragments | Only the two distinct winning lines need tab expansion | The rival expands 512 initial versions and 32 replacements |
| Hosts with 256 zero scores followed by 1 through 256 | The first score rises from 0 to 32, always below both requests. No bound entries are rewritten | The rival overwrites 256 then 257 entries and switches to its tree on the third rise |

These are selected work counts. They exclude dictionary costs, allocation,
other comparisons, reply construction and cleanup. They do not establish
elapsed performance. A single shallow query may favor direct scanning.
Interleaved edits bracketing the winning row can force repeated repairs
and then a second index build. A loose ceiling after mixed signed changes
can do the same. A sparse record list may use much less memory on flat
scores. Tab counting can add a pass when almost every line needs expansion.
