# A two-entry cache for repeated text pages

**This is a niche optimization.** When a small number of page variants differ at a
stable but unknown byte, remembering one difference can save many full
equality checks. On the two-variant test an optimized fixed cache already
achieved the same four output builds. The gain was in rejecting wrong
candidates. On a three-page cycle or a sequence of edits the native
uncached transform did less work. There is no general speedup claim.

## Transfer and competitors

The new application classifies each byte of a packed immutable text page
in input order. The output is a fresh or shared immutable byte string of the
same length. Values 0–4 denote ASCII space/tab/CR/LF, digit, letter or
underscore, other printable ASCII, and everything else. The cache works
for any fixed pure transform on equal-size byte strings when result sharing
is allowed. The payload analysis below is specific to one-byte translation.

Run `python3 -B independent.py` with CPython 3.10+. Each method starts
cold on each trace and seed. A scalar reference checks all bytes in order,
both at return and after discarding the cache. Seeds 17 and 43 each give
128 calls per trace with B = 512. The comparisons cover 8,960 replies.

- **Direct** calls `bytes.translate` on a packed 256-byte table. This avoids
  a Python lookup per byte and the temporary row references of a join.
- **Prior** uses the previous single-entry policy, last-byte veto, failed
  probe budget and table-row join. All lines end in newline, so the veto
  is deliberately uninformative.
- **Fixed** wraps native translation in a two-entry move-to-front cache.
  It checks bytes 0, B/2 and B−2 before full equality. **Capped** adds
  the prior failed-probe budget. These controls separate cache capacity
  from discovery.

Each method evaluates the classifier 256 times at setup per run. Prior
keeps 256 row references and 256 logical row bytes, with B row selections
per build. Native methods keep one 256-byte table. A cache retains at
most one or two input/output pairs. The test harness stores replies
separately.

## Learn one useful offset

The improved cache starts with offset zero. After a failed full comparison
with the most recent page, it can scan the two inputs for the first
difference and replace its probe offset. A different sampled byte only
rejects a candidate. Identity or full equality is required for a hit.
Every miss installs its input and output, including during cooldown.

**Scan** searches after every eligible failure. **Earn** starts with one
search and requires two verified hits to fund another. This can get stuck
after an abrupt switch. **Renew** also restores the search allowance on
every fourth failed full comparison. These constants are design choices.
The mechanisms draw on memoization, move-to-front lists, discriminating
byte tests and token-bucket rate limiting.

## Attempts to break reuse

Each row combines both seeds. Entries count actual output builds out of
256. Multiply by 512 for bytes written. Direct always writes 131,072 bytes.

| Trace | Prior | Fixed | Capped | Scan | Earn | Renew | Renew bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mix | 228 | 4 | 228 | 4 | 4 | 4 | 2,048 |
| Switch | 175 | 74 | 176 | 74 | 74 | 74 | 37,888 |
| Cycle | 256 | 256 | 256 | 256 | 256 | 256 | 131,072 |
| Walk | 256 | 256 | 256 | 256 | 256 | 256 | 131,072 |
| Trap | 256 | 68 | 256 | 82 | 256 | 114 | 58,368 |

- **Mix** randomly interleaves fresh copies of two pages differing at one
  late offset outside the fixed probes. Both Fixed and Renew made 252
  successful comparisons, visited 381 slots and wrote 649 cache references.
  Fixed made 129 failed comparisons and tested 1,143 byte pairs. Renew
  made two failures, tested 381 pairs and read 954 more pairs in two
  discovery scans.
- **Switch** moves from two variants to unrelated pages, to a new pair
  differing at an early offset, then to a shared object. Renew had 120
  equality hits and 62 identity hits. Fixed had the same hits but 74
  failed checks against Renew's four. Renew scanned 1,007 pairs.
- **Cycle** rotates three variants through two slots. **Walk** changes one
  new late byte each step. Neither gives a hit. On Walk, Scan inspected
  15,227 pairs during discovery, Earn 941 and Renew 4,449. Renew still
  made 506 slot visits, 1,024 reference stores and 34 failed checks.
- **Trap** starts with 32 Walk calls then alternates a different pair.
  Earn kept the wrong probe and missed all repeats. Renew recovered
  142 hits, at a cost of 1,903 discovery pairs and 16 failed checks.
  Fixed still built 46 fewer pages than Renew.

## Probe costs and loss bound

The script reports guard and discovery pairs, slot visits, reference
stores, skipped candidates, debt decrements, credits and renewals. Its
payload ceiling charges 3B per build for input, table reads and output,
2B per full equality attempt and two bytes per sampled or scanned pair.
Equality may stop early. This accounting excludes pointer traffic, Python
loop overhead and hardware effects. Smaller ceilings alone cannot establish
actual speed. For Renew the modeled saving covers probes when
`3B × hits > 2B × equality attempts + 2 × (guard pairs + scan pairs)`.

For any L consecutive calls, debt drains by one per call when positive.
Each failed check adds eight and is allowed only at debt at most eight.
Debt never exceeds 16, so failures F ≤ 2 + floor((L−1)/8). With H hits,
Renew performs at most 1 + floor(H/2) + ceil(F/4) searches. Each costs
at most 2B. Each hit saves 3B and spends at most 2B on successful
equality, covering the hit-funded scans. Guard reads cost at most 4L.
Thus extra logical payload above Direct is at most
`4L + 2B × (F + 1 + ceil(F/4))`. For a cold run replace ceil with floor.

Prefer Direct when pages are unique or the active set cycles beyond two.
A known discriminating column also makes discovery unnecessary.
