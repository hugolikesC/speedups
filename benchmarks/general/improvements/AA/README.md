# Reverse sums for clipped counters with shared reset detection

Consider six queues of capacity nine. The last batch delivers 18 items to each even ID, none to odd IDs, then subtracts nine everywhere before clipping. Every initial depth has become irrelevant. A bound based on total arrivals still allows either sign, and there is no single depth shared by all six queues.

The same issue arises with opposing pixel masks and panels of different widths. The method here searches for a common reset while independently proving when each key has seen enough history. A key with several initial values needs only one function of its starting value.

## Contract

`improved(payload)` accepts a kind, a positive integer capacity C, an ordered sequence of key and start pairs, and an ordered sequence of rows, all in a single tuple. Starts lie in [0, C]. Each step adds its integer increment and immediately clips to [0, C]. The result is a tuple of final integers in request order, including duplicates.

* Exposure adds the bias and the nearest integer to (scale × mask byte) / 255. The scale is nonnegative and masks cover all requested pixels.
* Queues subtract nonnegative service from the occurrence count of the requested byte in that row.
* Wrap uses the signed ceiling of ASCII line length divided by positive panel width. The sign is +1 or −1.

Rows and requests are immutable sequences. Only final values are observed, and a row's increment depends on the key independently of all states. All preparation and storage are local to the call.

## One function for every start of a key

Read exact increments backwards. Include zero in the running sums. Let s be the latest sum, M the maximum so far and m the minimum. Until the answer becomes constant the processed suffix maps a start x to

    clip(x + s, M, C + m)

Initially this is the identity. Suppose the current output interval is [L, H]. It lies inside [s, C + s], so the existing output clamp absorbs the input clamp of a newly prepended step after translation by s. Adding that step's increment to s gives t. The new result is clip(x + t, L, H). Since x ranges from zero to C, its bounds tighten to max(L, t) and min(H, C + t) whenever the intervals overlap.

At t ≥ H every start yields H. At C + t ≤ L every start yields L. This proves the stopping rule at spread C or greater, including overshoots in either direction. For example, with capacity ten and forward steps +8, +5, −2 the reverse sums are 0, −2, 3, 11. Crossing the old upper endpoint eight fixes the answer at eight. No earlier step can change it.

Each completed function is saved by key. A later shared proof leaves those functions valid for their original inputs. A function computed from just a known reset's tail is evaluated at the reset value and stored as a constant.

## When to continue the shared search

The original forward interval method propagates a common enclosure. The original backward checkpoint method tracks two requirements over at most 64 rows. The competing monotone run method searches arbitrarily far but can lose a proof at a sign change. For example, +6, −1, +6 forces ten at capacity ten. Neither positive run suffices on its own. The approach here combines familiar clipped translations and per-key memoization with a schedule that limits the work spent on an uncertain shared proof.

This implementation resumes the backward checkpoint method. To reach the upper endpoint at a candidate boundary require a start at least C − up. To reach zero require at most down. Initially both counters are zero. Prepending a row with increment in [a, b] adds a to up and subtracts b from down. Clipping preserves each threshold while its proof remains active. Restart a negative counter at the current boundary. Reaching C proves the corresponding endpoint for every key. Queue service allows only the drain proof. For panels, the widest width gives the smallest move. An opposing proof with zero progress restarts on any nonempty move without computing the narrowest width's quotient.

Start with four bound reads per request. Before solving a new key, extend the search by the number of exact rows used for the preceding distinct key. A single exposure or panel request goes straight to the exact calculation. A queue also advances the shared search **before** counting a string, by one bound read per complete 64 bytes. A large count can thereby pay for its own elimination.

A queue proof can arrive after the exact scan has already passed the proved boundary. Starting the processed suffix at zero is still correct. Some reachable state at its entrance leads to the proved zero. Every step is nondecreasing, so starting lower also leads to zero there. This permits stopping immediately without undoing processed rows.

## Cost and limits

Let Q count requests and N count rows. For each distinct key let d be the number of reverse steps until its function becomes constant, capped at N. Imagine running the shared search without a budget. Let D be the depth of its first successful proof and R the number of rows following its proved boundary. Set both to N on failure. Every d is at most D because a successful proof erases all starts in that suffix.

Charge one unit for a bound read or an exact step, adding one per full 64 arrival bytes to a queue step. Let S sum exact costs through d for each distinct key. Let T sum them only through min(d, R). With ordinary integer costs, expected constant dictionary operations and tuple iterators, total work is

    O(Q + min(S, D + T))

The proof cursor moves only backwards. It spends at most D reads and at most 4Q + S reads. Completed scans pay for their next probes. At most one key can have up to D unpaid basic steps, and extra byte costs are paid in advance. Thus exact work while the search remains pending is O(D). Subsequent reverse scans cost at most T, which equals S if the search failed. Independently, no reverse scan needs more than d steps. Bounded short replays add O(Q). This analysis counts work without estimating execution time.

Two specializations reuse the competing method's monotone replay and exposure palette ideas.

* An early reset with at most eight remaining rows permits short forward replay. Queue tails must also fit 512 arrival bytes. One-direction exposure or panel tails can use one final clamp.
* Exposure tables are considered only after the shared search finishes. Discovery and conversion each visit at most R rows. The cell budget is at most eight times R and assumes at least three potential uses per cell. Scales below 64 use runs of equal rounded values. For positive scale the first byte giving at least value v is the ceiling of (255v − 127) divided by scale. Zero scale needs one constant run.

Table setup therefore costs O(R) when reached, already covered by the search that reached it. Storage including output is O(Q) plus up to O(R) for palette work. Large integers, long byte scans, repeated keys that inflate estimated table reuse and dictionary costs can all affect practical results. With distinct keys, very high capacity and small varying increments, all QN updates may survive. The extra proof and function construction can lose to simple forward replay. A shared reset just beyond the first probe can also cost an extra exact scan compared with an uninterrupted search.

## Checked examples

Run `check.py` with the original and competing Python source files as its two arguments. It compares all five implementations against an independent forward calculation on both visible seeds, bounded exhaustive cases, varied histories and directed edge cases. It checks saved replies, strict types, tied starts, overshoots, delayed proofs and table entries.

Each example below has six distinct keys and 96 rows. The checks verify the first constant depth by replaying suffixes from both endpoints. The counts follow from those depths and the search schedule. The two previous backward methods each require all 576 individual updates here, in addition to their searches.

| History | Exact depths | Shared bound reads | Exact updates |
| --- | --- | --- | --- |
| Opposing mask endpoints | 1 for each | 29 | 6 |
| Alternating queue IDs as above | 1 for each | 29 | 6 |
| One narrow panel and five wide panels | 6 and five times 14 | 86 | 76 |

The first two cases spend 24 initial bound reads and five more before the remaining keys. Each queue string has 54 bytes. In the panel case the moves repeat a five-character insertion and two single-character removals at capacity six. Width one drifts upwards while widths five through nine drift downwards.

The same approach fits independent warehouse bins with per-bin signed stock corrections and finite capacities. Different bins may fill or empty on different days. Coupled transfers, observable rejected deliveries or a requirement to report every intermediate stock level invalidate the shortcut.
