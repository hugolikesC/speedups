# When the last edit triggers a full rebuild

A conjunction of editable filters can often reuse one known failure per row. The proposed implementation also has a second representation for nearly universal delivery constraints. It keeps a list of exceptions for each disk and the number of disks rejecting each point. The switch between those representations exposes a large avoidable cost.

## A conversion with no remaining work

Consider R points on a horizontal line with integer coordinates from 0 through R − 1. There are M distinct disks. Disk j is centred at (0, j) and has squared radius (R − 1)² + j². Each covers the entire bounding box, with the rightmost point exactly on its boundary. Initial classification takes M box checks and no individual point tests.

Move the last two disks, in declaration order, to centres two units above the line and give each radius one. All occupied tiles fail each coverage check. Each edit tests all R points. After the first move there are R exceptions, exactly at the threshold. After the second there are 2R. Every point is already hidden and the final answer remains unchanged.

At that point the implementation rebuilds rejection buckets for the remaining edits. The remaining sequence is empty. Each point passes M − 2 disks and fails the next one, so the conversion alone performs R(M − 1) point tests. The rebuilt initial answer is then discarded.

| Points | Disks | Point tests for both moves | Extra tests for conversion |
| ---: | ---: | ---: | ---: |
| 8 | 4 | 16 | 24 |
| 32 | 32 | 64 | 992 |
| 64 | 128 | 128 | 8128 |
| 128 | 256 | 256 | 32640 |

The extra tests are derived from the input and the proposed control flow. The audit counts the two point scans in a separate demonstration. Both columns exclude box checks, grouping, exception updates, allocation and copying. With bounded cost per arithmetic operation, the useful work on this family is linear in R + M. The unused conversion adds a product term.

**Defer conversion until the next effective edit.** Once the threshold is crossed, record a pending switch. Equal replacements can still reuse the last frame. If another effective edit arrives, install it in the current rule vector and start the bucket algorithm there. Append its initial answer as the answer to this edit, then its remaining answers. That first frame is now needed. A single edit can add at most R exceptions, so the pending state holds at most 2R. If the stream ends, no conversion is needed. This works because the filters are pure and complete answers depend only on current rows and rules. It also applies when an inventory dashboard switches from maintaining rare stock exceptions to indexing excluded products.

The demonstration starts with universal box coverage and uses the original direct evaluator as a stand-in for any complete evaluator at restart. It tests the handoff when the batch ends immediately, when only equal replacements follow, and when later edits restore both constraints. It changes no code in either implementation.

## Overlapping searches through concatenated records

A second test models hiding snippets that contain an excluded byte sequence. Use n short snippets of eight repeated letters and one longer snippet of the same letter with length L = 4n. Two successive changes to one exclusion leave all rows exposed for the final test. The first replacement misses. The second is the long snippet itself. One real match rules out accepting everything based on the longest line.

The packed buffer has N = 12n bytes and C = n + 1 lines. The proposed search permits floor(C / bit_length(C)) successful searches before switching to separate lines. Every one of these hits in the test starts at the next short line and crosses its boundary. The start advances by just eight bytes. For n = 2048 there are 170 hits of length 8192, spanning 1392640 bytes with repetition in a 24576-byte buffer. This counts lengths of successful packed matches. It makes no assumption about machine instructions used by byte search.

The independent final-stage implementation in `audit.py` also caps packed searches at floor(N / L) for a nonempty phrase. Total successful hit lengths are then at most N. The example takes three packed hits before individual line checks. The gaps preceding the hits are disjoint. No skipped line can contain a valid match because the search found the earliest start, and if that hit crosses a boundary any later start in that line crosses it too. Resume at the next line, preserving overlapping matches there. Empty phrases reject every row. This bound leaves the initial copy and the cost of checking the remaining lines. Earlier fallback may lose when matches are rare.

## Scope of the checks

Run `audit.py` with the original module and the proposed module as its two arguments. The independent reference rebuilds the union of failures after each edit. It uses integer mask addition, explicit byte windows and squared Euclidean distance. Both implementations must return an exact tuple of byte strings in row and edit order. The audit checks every retained reply again after all jobs.

The machine tests exhaust every three-edit sequence for three binary rules. The delivery tests exhaust two edits to a pair of rules chosen from four disks. The snippet tests exhaust triples of binary words of length up to two, assemble repeated lines and empty boundaries, and try every binary phrase through length four. They also check the bounded search separately. Other cases cover empty inputs, reordered candidates, large integer masks and coordinates, threshold crossings, repeated replacements and later recoveries. These finite tests cannot rule out every error or establish elapsed performance.
