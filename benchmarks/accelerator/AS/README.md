# Drawing layer preview priorities

A drawing editor has room for eight brush replay jobs in its next preview. It favors jobs with the most estimated visible paint. Each job describes one brush contribution to a 256 by 256 pixel tile. The rasterizer supplies the touched pixel count before layer opacity and brush flow are applied. Two different tiles can have the same summary. The editor needs their separate positions in the current queue.

## Inputs and ranking

The initial settings and each frame's replacements use the same 44 fields. All replacements take effect before ranking, regardless of their order.

| Fields | Meaning |
| --- | --- |
| `opacity_0` through `opacity_15` | Layer opacity from 0 to 255 |
| `parent_0` through `parent_15` | Group from 0 to 3, or −1 for an independent layer |
| `group_0` through `group_3` | Group opacity from 0 to 255 |
| `flow_0` through `flow_7` | Brush flow from 0 to 255 |

In each job, bits 19 through 22 encode the layer, bits 16 through 18 encode the brush, and bits 0 through 15 encode the touched pixel count minus one. A full tile thus fits in the same format as a single pixel.

Combine two opacity values by multiplying, adding 127 and dividing by 255 with integer truncation. First combine the layer and its group if it has one. Then combine that result with brush flow. The raw score is this final opacity times the pixel count. An invisible layer can return zero without consulting the brush.

The second stage rounds the visible area up to equivalent rows of 256 fully opaque pixels. A score of zero has priority zero. Otherwise one priority band covers 65,280 raw units. Return the eight zero-based queue positions with the highest priorities, breaking ties by earlier position. For example, 257 and 512 fully opaque pixels both earn band two. The earlier job wins even if it covers fewer pixels.

## Workload

During a pan, a small set of visible layers persists across several updates. New fragments arrive in runs for one layer and brush while the editor adjusts opacity, moves layers between groups or changes tool flow. Fine pen strokes, markers and broad washes touch different ranges of pixel counts. The ordinary stream has 32 frames, including frames with no settings changes.

The adverse stream previews 28 alternative artboards. Each successive artboard replaces the settings and mixes jobs from many layer and brush combinations in drawing order. The editor has fewer opportunities to reuse a previously computed opacity.

## Two exact shortcuts

**Share the opacity calculation.** Factor the score into a layer and brush coefficient times a per-job pixel count. The specialist builds a 16 by 8 table on the first frame. After settings changes it recomputes the effective layer opacities and compares brush flows. A changed layer requires a row, a changed brush requires a column, and their intersection is calculated once. Other cells have identical operands. A move to an equally opaque group leaves the table valid, but the new parent must still be remembered for subsequent edits.

**Skip losing conversions.** A heap stores the eight best pairs of priority and negated position seen so far. Once full, let its lowest priority be c. A later position must strictly beat c, which is possible exactly when its raw score exceeds c times 65,280. An equal priority always loses the tie. The specialist can therefore skip division and heap insertion for lower raw scores and for equality. If all eight winners have the maximum priority of 256, no later job can enter.

A general runtime could split a pure expression at an intermediate value whose inputs recur much more often than the full request. It must track which settings produced the intermediate value, including selectors such as the parent. For monotone output conversions, an exact inverse cutoff can also move the admission test ahead of the conversion. This relies on the tie rule and on visiting positions in order.

## Checks and limits

The table counts changes to the two operands of each layer and brush coefficient, including all 128 cells at setup. Distinct job codes are counted over each complete stream.

| Seed | Stream | Jobs | Distinct job codes | Coefficient cells calculated |
| --- | --- | ---: | ---: | ---: |
| 1 | Pan | 4,947 | 4,778 | 384 |
| 2 | Pan | 5,269 | 5,027 | 408 |
| 1 | Artboards | 4,971 | 4,786 | 3,579 |
| 2 | Artboards | 4,983 | 4,824 | 3,584 |

The table can refresh cells that no job uses. It also costs work to inspect settings, decode each visited job, multiply by coverage and maintain the winners. A large tool palette, short queues or frequent replacement of most settings can make eager table construction expensive. Visible area is an estimate that ignores overlap between different jobs.

Run `python3 -B check.py` for fresh full rankings, separate arithmetic checks, frame prefixes, reordered updates, duplicate jobs, tied bands, parent changes and extreme queue sizes.
