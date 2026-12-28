# When sharing a range saves work and when it multiplies copies

**A niche win for compact reductions.** An edit queue cut ordered rigid-transform compositions from 12,338 to 2,249, compared with 4,337 for an independent online block cache. The same planner on a changing bitmap built **14.03 times** the direct payload despite reading far fewer source rows. These are deterministic work counts. They do not establish a general runtime improvement.

## Reproduce

Use Python 3.10+ with assertions enabled. The first command runs the independent controls and checks. The second adds the reviewed coalescer and two variants of its replay. Supply the matching, trusted source module.

```sh
python3 -B -bb independent.py
python3 -B -bb independent.py path/to/experiment.py
```

Each job replaces a half-open range of a list, then requests a reduction on the updated list. The queue is fixed. Items and outputs are immutable. Every answer must match a direct reduction in type, value and order. The harness checks the live list after every step, exhaustion, and all saved replies after dropping the iterator. A separate run through the public entry point checks the instrumented planner's scan and join totals. Cases use full consumption without early termination. The coalescer uses its default grain of 32. For short queues it partitions by edit and read boundaries, attaches a bit per consumer to each surviving or retired piece and caches shared pieces on first use.

## Ordered transforms in a drawing editor

Commands apply quarter turns and integer translations in order. The oracle walks the origin and the point one unit east through the commands separately. Their final displacement gives the rotation. Translation comes from the final origin. These transforms compose associatively and generally do not commute.

The direct control reduces each requested slice in one scan. The independent online control caches only complete aligned 128-command blocks on demand. Overwrites invalidate touched blocks. Length changes discard every block ending after the edit starts. Partial blocks are read afresh. Both controls start empty and neither reads ahead.

| Queue and method | Source items | Scans | Joins | Total compositions |
| --- | ---: | ---: | ---: | ---: |
| Six requests with four edits, direct | 12,344 | 6 | 0 | 12,338 |
| Online blocks | 4,280 | 39 | 96 | 4,337 |
| Planned | 2,199 | 20 | 70 | 2,249 |
| Nine full reads, direct or planned | 20,736 | 9 | 0 | 20,727 |
| Online blocks | 3,328 | 26 | 153 | 3,455 |

Each scan needs one fewer composition than its length. A sensitivity check over block widths 16, 32, 64, 128 and 256 finds the fewest compositions at 32 for the six requests (3,906) and 64 for the nine (3,087). The table keeps 128 fixed across inputs.

In the first queue the planner saves 10,089 compositions, with six header visits, 21 scratch records, 198 scratch probes, 70 rewrites, 86 shifted records and 20 candidate pieces. Replay tests 120 masks and accesses 20 slots 76 times, with 17 stores and 56 hits. Blocks require 102 partition steps, 93 lookups, 63 hits, 30 stores, 33 invalidation checks, 11 temporary victim references and 13 drops, peaking at 17 cached results. Every method removes nine commands, inserts four and shifts the same 1,768 surviving positions.

Nine requests exceed the planner's cap. It declines before examining the headers. Blocks still have 136 hits in 162 lookups with 26 stores, nine invalidation checks and eight drops. These counts are in different units, so subtracting a probe from a composition would be misleading.

## A growing result breaks the item heuristic

Each immutable raster row holds 64 bytes. Export concatenates rows to one flat `bytes` value. Direct uses one native `bytes.join` for each multirow answer. The ordered binary join is ordinary concatenation. Counts below sum the lengths of new payloads built by scans and joins. Empty replies, singleton rows and returned cached objects count zero. This measures logical construction volume, excluding allocator details, peak memory and the input data.

| Workload | Direct bytes | Planned left fold | Planned multiway | With copy gate | Last reply |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 full exports | 262,144 | 654,912 | 393,152 | 262,144 | 262,144 |
| 4 full exports | 524,288 | 3,268,160 | 655,168 | 524,288 | 524,288 |
| 8 full exports | 1,048,576 | 14,713,920 | 1,179,200 | 1,048,576 | 1,048,576 |
| Panel previews then sheet | 360,448 | 425,984 | 262,144 | 262,144 | 360,448 |
| Follow a moved viewport | 393,216 | 65,536 | 65,536 | 65,536 | 65,536 |

Between full exports, one different row near the bottom changes each time. Over eight exports the planner scans just 2,055 of 16,384 requested rows. Its 22 piece scans build 130,624 bytes and its 112 binary joins build another 14,583,296. Every left join recopies the long prefix. This leaves the claim about input volume intact. For independent arbitrary summands with no prior answers, a demanded occurrence skipped entirely could change a result. That argument sets no bound on output assembly.

The eight headers lead to 22 scratch records, 234 probes, 85 rewrites, 203 shifted records and 22 candidate pieces. Replay makes 176 mask tests, 120 accesses, 20 stores and 98 hits in 22 slots. Scans also slice 2,041 row references. The online block control reads 2,944 rows with 105 hits in 128 lookups, 23 stores and seven drops. Replacing its binary fold with a multiway join cuts construction from 9,035,776 to 1,236,992 bytes. Direct still builds less.

## Two ways to limit copying

* **Plan for the cost of the result.** Gather selected pieces in order and join once per reply. For positive fixed-width rows, budget one row's width per row in every nonsingleton piece, plus every row of every multipiece answer. Compare with the rows of all nonsingleton direct answers. A running union of demand masks detects repeated bits and hence multipiece answers in one pass over the pieces. Fall back to direct on ties or worse. Eight exports still pay for planning and 22 piece plus eight header checks before declining. Without the gate, the multiway version builds 120 route entries and gathers 120 temporary references. Seven panel reads followed by a full sheet go the other way. Reusing whole panels and joining four pieces once beats direct even after counting intermediate payloads.
* **Use the previous result as storage.** The standalone `previous` control stores one flat answer and its coordinates. Intersect the next request with the two surviving sides of the splice after translating the right side. Use byte views into the old answer for the overlapping runs. Fill gaps from the current rows and join the buffers once. Return an intact matching answer directly. No partition or lookahead is required.

With known positive row width, each surviving interval maps to a byte slice by multiplication. The intervals remain ordered and disjoint. Fresh gaps plus those slices therefore reproduce the requested bytes. A nonsingleton reply allocates at most its own payload once. Empty and singleton reads use existing objects. The method does not reduce the bytes that must be written for genuinely changed flat outputs.

For eight exports this one-slot control uses 14 interval checks, 14 byte views, 21 gathered references and eight assignments. The largest retained reply is 131,072 bytes. Old and new replies coexist during assembly. It visits the same 2,055 source rows as the planner and constructs the same 1,048,576 bytes as direct. The views still supply 917,056 bytes of the output. Nonconsecutive panel reads expose its limitation. It visits 5,120 rows against 2,048 planned. For six prefix inserts tracking one moved viewport, it aliases five replies and matches the planner's 1,024 visits. Aligned blocks discard 35 entries, read 6,144 rows and construct 786,368 bytes. All methods shift 12,303 list positions.

`items` counts logical source rows supplied to scans or gap collection. It excludes the contents of views read during assembly. `routes` counts block partitions, planned mask tests or built route entries depending on the method. `refs` counts gathered buffer or summary references separately from list slices. Setup, cache traffic and list shifts still matter. Queue construction, instrumentation, result comparisons and interpreter internals are excluded.

## Scope of the checks

The script exhausts 4,250 two-read cases for the last-reply method, varying both ranges, all splice positions and replacement lengths zero through two on lists up to length three. It also checks explicit accept and decline decisions for the copy rule, deletion to empty followed by insertion, and 32 seeded mixed queues. The reviewed planner admits 27 of those 32. On every full byte queue the gated volume equals the lesser of direct and planned multiway volume.

These techniques use standard block caching, piece tables, multiway joins and borrowed buffers. The copy rule assumes known positive row width and flat immutable answers. Changing encodings may invalidate that mapping. If a consumer cancels, a full-queue cost decision may be wasted. Cheap scans, small inputs and expensive list shifts can outweigh saved operations even when the counts favor sharing.
