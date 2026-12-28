# Skip a selector when the editable bits already agree

Suppose a scheduler has a current booking pattern of 1010 and a proposed pattern of 1110. Only the rightmost two slots may change, so the edit mask is 0011. The scheduler normally checks six calendars to decide which changes to accept. Here the only difference is in a locked slot. The answer is 1010 for every possible combination of calendars.

The test applies when selecting between two packed Boolean results. A page holds the current bits, proposed bits, an edit mask and the inputs to a selector. The proposal wins where both the edit mask and the selector have a set bit. All other positions keep their current values.

## Proving a call can be skipped

Take the bitwise XOR of the two candidates and intersect it with the edit mask using AND. A zero result proves the current page can be returned unchanged. This catches cases missed by testing only for equal candidates or an empty mask. If a bit survives, setting it in the selector changes the result. A selector returning zero leaves it untouched. The three masks alone cannot justify skipping that call.

The direct calculation already forms this intersection. Save it for the test. When it is nonzero, intersect it with the selector result and XOR the surviving bits into the current page. This flips exactly the positions that must change. Return one complete result per page in input order.

The inputs must stay stable, with aligned bits in nonnegative integers. The selector must always return a nonnegative integer, give the same answer for the same input and have no observable side effects. Skipping calls would change a program that logs every decision or relies on exceptions. Only result values and order are guaranteed.

## What the checks show

In `experiment.py` the direct baseline calls the selector on all 256 pages of each synthetic job. Every output page matched the direct result. In monochrome printing, the selector takes the union of 16 stroke masks per page. Testing the intersection reduced calls from 256 to 64 and stroke masks read from 4,096 to 1,024. Only 44 of those 64 calls led to changed pages. In scheduling, calls fell from 256 to 128 and calendar inputs read from 1,536 to 768. The examples fix the overlap. They give no estimate of how often real edits qualify.

A single relevant bit on each 256-bit page forced all 256 calls and added 256 tests. For a cheap selector that sums two disjoint row flags, skipping 64 of 256 calls saved 128 input visits and 128 final bitwise operations. That balances the 256 tests if each event counts equally. The comparison leaves out call and binding costs. A native loop and a Python branch can have very different costs.

## Setup and limits

Already packed inputs need no warm-up or persistent index. Each batch reads every page and writes all the answers. Packing raw data can require another full pass. An optional policy uses the baseline for batches under 64 pages. Otherwise, it samples eight evenly spaced pages and uses the test if at least four intersections are empty. The probes add 16 bitwise operations and eight tests plus indexing and counting. The full pass revisits those pages. When only the eight probes required decisions, the policy chose direct and made 256 calls where testing every page needed eight.

## Applying the test to bytes

In `trial.py` each edit permission is a byte equal to zero or one. Multiplying the packed permissions by 255 expands each byte independently without a carry. Intersecting this mask with the XOR of the two rows identifies exactly which replacements need validation.

One program accepts grayscale repairs closer to a reference exposure. Another checks ASCII proofreading edits while preserving letter case and punctuation. A third checks revised quantities against stock and pack sizes. The adverse job proposes edits to nearly every quantity on short order forms, leaving little work to skip and few positions over which to spread conversion costs.
