# Office equipment pickup slots

An equipment desk quotes pickup times for laptops, display adapters, conference speakers and projectors. Each row asks when the whole requested quantity could be collected. A quote leaves inventory unchanged. Two identical requests therefore receive the same answer even when there is only one unit left.

## Inputs and results

A request uses one byte. Its top three bits select a desk from 0 through 7, the next two select the equipment kind, and the low three hold the quantity minus one. Each desk has four equipment pools. For an item `i`, the pool is `i // 8`, the desk is `i // 32` and the quantity is `1 + i % 8`.

The initial snapshot provides four kinds of fields. Each active desk has a complete set of pool fields. Each frame first replaces the specified values, then issues all the quotes in the given order. Delays are relative to the current snapshot.

| Field | Meaning |
|---|---|
| `desk_d` | Minutes until desk d can serve customers, or −1 for closed |
| `free_p` | Units ready in pool p |
| `back_p` | Units in its next announced return batch |
| `wait_p` | Minutes until that batch arrives |

Both counts and return delays are nonnegative. If the desk is closed, the raw score is −1. Otherwise ready stock can be collected when the desk opens. If more units are needed, the score is the later of opening and the next return. Insufficient combined stock gives −1. Further batches are unknown. The scalar calculation reads the return count only when current stock is short, and the return time only when that batch can fill the request.

The board offers appointments now and every 15 minutes through 120 minutes. The result is the first usable slot numbered 1 through 9, or 0 if none is available. For example, a desk opens in five minutes with two laptops ready and two due in 31 minutes. Requests for two, three and five laptops receive codes 2, 4 and 0.

The ordinary stream keeps a queue through small stock movements and revised estimates. Groups occasionally arrive, leave, rotate or change priority. The adverse stream models successive event sessions with fresh queues and broad inventory updates. Both use the same rules.

## How the specialist works

Each call builds its own field routing and 256-byte output table. A desk update can affect four pools. An inventory update affects one. A bit mask combines those effects before any pool is rebuilt, including on the first frame.

Counts above eight are interchangeable because eight is the largest request. A time can also be stored as its slot code. For two delays inside the horizon, rounding the later delay up to a slot gives the larger of their two slot codes. If either delay exceeds the horizon, the combined appointment is unavailable. A closed desk masks every quantity. Return updates still enter the stored state while the desk is closed, so reopening uses the latest figures.

For a pool with ready count `a` and combined count `b`, both capped at eight, the table row consists of three consecutive runs.

* The first `a` quantities get the opening slot.
* The next `b - a` quantities get the combined slot.
* The other `8 - b` quantities get zero.

These cases cover exactly the branches of the scalar calculation. Each row occupies eight adjacent table entries. A changed queue is packed in its original order. A single `bytes.translate` gathers one answer per request, preserving duplicate positions. The specialist retains the previous immutable reply when the displayed bytes agree.

## Transfer and costs

A general runtime could group a bounded request domain by shared fields, invalidate groups on potential dependencies, then gather the current order from a dense table. This also works for new orders and requests that were absent on earlier pages. The time projection and stock bands require application knowledge. Without those rules, a runtime could reevaluate the individual quantity keys of a changed group. Narrow byte storage requires bounds on both request keys and answer codes.

Setup visits all input fields. Each frame visits every replacement and rebuilds up to 32 rows. Comparing queues, packing changed items, gathering and creating a new reply can each take linear work in the queue length. Sparse requests can leave much of the table unused. Frequent session changes can require nearly every row and output to be rebuilt. All answers remain in the result.

## Checks

Run `python3 -B check.py` with Python 3.10 or newer. The checks compare fresh scalar results and complete specialist replies with an independent search over the nine appointment times. They cover a hand-worked queue, all 256 request codes, time boundaries, a reopening after updates, and all 64,800 combinations of projected inputs and quantity. The generated streams use seeds 1 and 2. The script reports request counts, field replacements and queue changes.
