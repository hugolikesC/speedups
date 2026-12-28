# Transfer test of bounded loop replay

**Bounded loop replay is a useful niche optimization.** The reviewed method saved 30,720 of 32,768 callbacks on a new joystick sweep. An equally long stream with a perfect 64-byte period defeated every attempted jump. I found no wrong answer or violation of the stated trial and extension bounds. The evidence supports guarded use for expensive deterministic steps with exploitable repeated sections. It does not establish a general runtime gain.

## New application and competitors

A joystick decoder integrates signed displacement and emits ordered pairs of direction and sample value on changes. Values below 48 or at least 208 engage left or right, 96–160 centers the stick, and intermediate values retain its direction. This gives a three-state transducer with silent ticks and variable output. Additional phase counters exercise large signed totals and control cycles independent of the input period.

The reference processes every byte. An independent competitor memoizes individual transitions with a fresh 256-entry LRU per stream. The table gives **actual transition calls**. Direct calls equal input length. The last column includes the optional improvement below, with the reviewed replay method as fallback.

| Input | Bytes in | Bytes out | LRU | Reviewed | Improved |
|---|---:|---:|---:|---:|---:|
| Held right | 32,768 | 2 | 2 | 64 | 2 |
| Ascending and descending sweep | 32,768 | 514 | 18,798 | 2,048 | 1,024 |
| Four neutral-ended packets | 32,768 | 32,768 | 18 | 32,768 | 64 |
| 17-frame motif | 32,759 | 30,832 | 13 | 32,759 | 17 |
| Packet defect 17 bytes from end | 32,768 | 32,772 | 19 | 32,768 | 32,768 |
| Mixed samples | 32,768 | 27,692 | 21,805 | 32,768 | 32,768 |
| Phase 257 | 32,768 | 43,606 | 32,768 | 32,768 | 900 |
| Phase 2,049 | 32,768 | 43,690 | 32,768 | 32,768 | 32,768 |

**Why exact periodicity can lose.** Repeat four distinct 16-byte packets. Each starts with the same neutral sample and leaves the stick centered. Every checkpoint has the same slot. The previous packet always overwrites the record needed to recognize a four-packet loop. Every eligible trial therefore compares unequal neighbors. The method made 2,048 probes and 511 failed trials covering 8,176 bytes. This failure persists for arbitrarily many repetitions.

## Improvement tested

Try one global period before sampling control states. Search for the first recurrence of the leading 16 bytes at distances 1 through min(2,048, floor(N/2)). For candidate p, compare the final 16 shifted bytes, then the interior. Together with the search hit these prove equality at every pair of positions p apart. If discovery fails, delegate the untouched stream. No callbacks have run yet.

Once proved, compare controls only at multiples of p. Use one Brent-style checkpoint with doubling spans capped at the largest multiple of p up to 2,048. Equal controls imply identical future transitions for a whole cycle because the input phases match. Multiply the signed total difference and append the exact intervening output in bounded groups. Process any remainder directly. On exhausting the search, finish scalar without redoing work. One checkpoint suffices, with at most 12 installations and fewer than 6,144 actions under observation. The first candidate can hide a true longer period, as in the tested sequence of repeated blocks A, A, B.

## Costs that callback counts omit

- All methods append the complete output and freeze it once. Direct and LRU also perform N additions and N append calls. LRU performs N lookups, one insertion per miss, a recency update per hit, max(0, misses − 256) evictions and a final clear. The sweep caused 18,542 evictions. The packet case had only 18 misses but still needed 32,768 lookups.
- Reviewed replay allocates 256 slots on the listed inputs. Each probe reads a leading byte and replaces one record. The sweep took 129 probes, 128 scalar batches, 512 trial bytes and 30,208 extension bytes. It used 40 scratch bytes and 15 bulk appends. The improved sweep used two checkpoint comparisons, two installations, 40 scratch bytes and 16 bulk appends.
- The improvement requests one search over at most 2,063 bytes, then up to N−p−16 bytes of shifted comparisons, using views. Search span and requested comparison widths are distinct from physical reads. For packets the width was 32,688 bytes, with one checkpoint comparison, one installation, 2,112 scratch bytes and 16 bulk appends covering 32,704 output bytes. Phase 257 used 768 comparisons, 10 installations, 2,736 scratch bytes and 18 bulk appends.
- A final-byte defect costs 16 verification bytes before fallback. A defect 17 bytes from the end costs 32,688 before the same fallback. Phase 2,049 paid 32,751 verification bytes and 4,095 comparisons without saving a callback. The added pass forfeits the original false-trial bound. Keep it optional for streams expected to repeat throughout. Avoided calls, additions and appends must cover discovery, comparisons and copies. No clock measurements were taken.

Run `python3 -B independent.py` standalone or append the reviewed module directory to include the original method. Both runs passed 10 examples and 177 boundary checks. Tests compared whole results, including ordered bytes, then rechecked saved example replies after later calls. They cover empty and partial streams, nonzero starts, single-byte defects, and both sides of the period cap. No exhaustive performance or correctness claim follows.
