# Weak identity caching for rotating timetables

**Verdict — niche optimization.** The borrowed-view cache produced correct
answers and resisted scans well with stable routing. Its benefit could largely
disappear with only eight live blocks, eight slots and no hint collisions
within a pass. Changing only the hints took the same 256 ordered requests
from 8 full evaluations to 232. Immediate weak identity LRU needed 8 in
both cases. No elapsed speed follows from these counts.

## Independent application and controls

A scheduling client repeatedly queries availability for shared resources.
Each immutable view holds 240 minute flags. A full scan returns the start
and length of the earliest longest opening and the total free minutes.
The fixture varies both start and length. Every input stays alive for the
whole trace, so weak expiration cannot explain a miss.

Each policy starts empty, accepts the same view objects in order and has
room for eight results. The routed control replaces on every miss in
`hint % 8`. The associative control uses an ordered map keyed by the integer
object address, **verifying a live weak reference by identity** before reuse.
Recycled addresses cannot supply a hit. Both controls and the proposed
variant bypass inputs below 64 bytes. None retain views in answers.

**Proposed variant.** Credit an associative resident with one bit on a hit.
On a full miss, inspect the least recently used victim. If live and credited,
clear its bit, move it to the back and leave the new result uncached.
Otherwise admit immediately. This needs no hint stability, ghost table or
global admission pause. Each bypass spends a distinct earlier hit. After a
full hot pass, up to eight intervening one-off misses can be absorbed before
the next pass renews credits. Repeated hits on one resident still buy only
one credit for that resident.

## Results

All entries below count actual full scans. Direct evaluates every request.
The target uses its defaults. Disabling its pause preserved its scan count
on all seven main cases.

| Case | Requests | Distinct views | Target | Routed | Weak LRU | Credit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable resource hints | 256 | 8 | 8 | 8 | 8 | 8 |
| Current rank hints | 256 | 8 | 232 | 256 | 8 | 8 |
| Six intervening views, stable | 240 | 104 | 104 | 200 | 232 | 104 |
| Six intervening views, rank | 240 | 104 | 216 | 232 | 232 | 104 |
| 24 intervening views, stable | 528 | 392 | 392 | 520 | 520 | 520 |
| 24 intervening views, rank | 528 | 392 | 504 | 520 | 520 | 520 |
| Sixteen fresh cohorts, two passes each | 256 | 128 | 248 | 128 | 128 | 192 |

The first pair rotates eight resources by one each pass for 32 passes.
Resource hints follow the object. Rank hints follow its current position.
Each pass uses the same eight distinct hint numbers either way. With rank
hints the original residents get a matching return only every eighth pass.
In each gap experiment, two warm passes precede 16 rounds of new resources
followed by a rotating hot pass. Ordered reference outputs match across
the two hint choices for every pair.

The refresh family tests stable positions with changing content. For ten
cohorts of eight, repeated 1, 2, 3, 4, 5 and 8 times per cohort, the target
used 80, 152, 216, 280, 296 and 296 calls respectively out of 80, 160,
240, 320, 400 and 640. Immediate routing and weak LRU always used 80.
A second touch can pay for admission without reusing the answer. At four
passes, switching off the pause reduced 280 calls to 232. The credit
variant used 152 and still lost to immediate admission.

## Discovery, maintenance and limits

Fixtures supply one owner of `240 × distinct views` bytes plus one window
per distinct resource. Constructing these windows solely for caching must
be charged. Stable IDs are supplied in the stable cases. The rank cases
require no reverse lookup of a resource number. Setup is eight four-field
slots for the target, eight empty positions for immediate routing, or one
empty ordered map growing to eight records for the associative methods.
Each map entry has an integer key, weak reference, result and flag, plus
map and order bookkeeping. Equal result capacities do not imply equal bytes.

For the six-view rank gap, all caches routed 240 requests. The target
made 304 resident or challenger checks including empty probes, 72 weak
reference requests, 8 result writes and 144 skipped admissions. Credit
made 240 identity-key lookups, 232 weak checks, 8 weak reference requests,
8 result writes, 136 hit moves and 96 pops with reinsertion. Ordinary
weak LRU made 240 lookups, 8 weak checks, 232 weak reference requests,
232 result writes, 8 hit moves and 224 pops. These operations have different
costs. Each full scan avoided saves 240 flag visits. The 112 scans saved
by credit against the target here must cover any added setup, mapping and
maintenance costs. The 24-view stable gap reverses that result by 128 scans.

Use stable routing when already available. For volatile ranks and short
gaps, the credited map merits testing. For repeated quick replacements,
immediate admission is safer. A one-pass stream can favor direct calls.
These tests require pure deterministic operations, unchanged live wrappers,
bounded detached answers and serial use. They do not establish performance
on rewrapped content, high concurrency or arbitrary callback costs.

Run `python3 -B independent.py` for the independent controls. With the
reviewed module importable as `experiment`, run
`python3 -B -c 'from experiment import Memo; from independent import main; main(Memo)'`.
Each batch, including empty batches, is checked against direct evaluation.
Saved replies are checked again after cache destruction. Separate checks
drop a live wrapper, verify its release on regular CPython and retain its
answer across replacements. The target's maintenance inequality held on
all tested traces.
