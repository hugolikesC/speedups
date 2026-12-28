# Sharing a cycle across repeated actions

`candidate.make` implements the trusted interval API. It accepts the reference class for compatibility. The engine needs only the items, scanner, ordered associative join, identity, width and state count. It assumes immutable inputs and results, deterministic operations and the exact split law for the scanner.

## Repeated positions

Repeating one position defines a function on a finite set of states. Its edge from a state carries the contribution returned by scanning that one item at its original offset. Following edges must eventually reach a cycle. Different starting states can enter the same cycle at different points.

The engine chooses one anchor on each discovered cycle. A forward walk records the product from the anchor to each possible stopping point. A backward walk records the distance and ordered product to the anchor from each visited state, including states outside the cycle. When a new path meets a known route it inherits that route's anchor. Nothing requires removing a prefix by division.

For example, suppose the next states follow A to B to C to A. Nine steps from B pass through B and C, then two whole turns starting at A, then one step from A. Compose those three contributions in order. The engine can share the whole turns across every starting state. A request ending before the anchor uses the individual transitions. One unfinished walk per position can extend earlier prefixes.

Complete turns use doubling. The engine also remembers requested products for each nonzero hexadecimal digit at its place, such as 3 turns or 48 turns. A 63-bit count has at most 16 such digits. Once those products exist, at most 15 joins combine them. A previous count can also be extended by one cached product. Only identical complete turns are regrouped.

For S states and m visits, a cold call uses at most min(S, m) one-step scans and O(min(S, m) + log(m + 1)) other operations. Each cycle needs at most 232 digit products including the powers of two. Prefixes, routes and transitions use linear space in the states visited. Alternating short walks before the anchor can still require many joins. Costs assume compact contributions.

## Ranges and edits

A sparse binary tree retains one incoming state and result per reached segment. Alternating incoming states can force recomputation. A long whole-array request builds it immediately. Small requests and the first isolated long partial range use the scanner directly. An edit removes that position's graph and its block's ancestor path. A last write wins, including duplicate positions. The engine retains at most 512 exact replies. When the edge count exceeds the larger of 4,096 and twice S, the next repetition miss discards graphs other than the one being used. Clearing retains the edited items.

## Checks

Run `python3 -B check.py path/to/interval.py` with the reviewed reference file. The checks include opaque unhashable values, ordered permutations, offset-dependent costs, interleaved edits, saved replies and both ends of the repetition range.

The following counts include construction on first use. The long-run test asks for 2⁶⁰ + 123 visits from each of 31 states on one cycle. The range test uses 256 items in blocks of eight. Its second request changes a contribution while preserving the state transition.

| Request | Reference scans | Candidate scans | Reference joins | Candidate joins |
| --- | ---: | ---: | ---: | ---: |
| All 31 runs | 31 | 31 | 2,046 | 197 |
| First whole range | 1 | 32 | 0 | 31 |
| Same range after one edit | 32 | 1 | 31 | 5 |

The first whole range is an adverse case. Both engines scan 256 items, and immediate indexing adds calls and joins. After the edit the candidate scans eight items and the reference scans 256. These counts exclude Python bookkeeping and the internal cost of each callback.
