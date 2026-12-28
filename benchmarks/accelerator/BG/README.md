# Journey previews on a model railway

A timetable editor previews a batch of proposed journeys under the current turnout plan. A repeated journey can belong to several timetable entries. Each preview runs independently with the settings fixed for the trip. The editor needs one answer per entry in its original position. It does not simulate contention between trains.

## Route and display rules

The exhibit has four independent loops. Each has twelve positions with two parallel tracks. Local block `2 * position + track` ranges from 0 to 23. The global block number adds 24 times the loop number. A request is 24 times the global departure block plus a local destination on that loop. All 2,304 requests are valid.

Each of the 96 fields `exit_0` through `exit_95` holds an integer from −90 to 90. A positive setting advances one position on the same track in that many seconds. A negative setting changes tracks while advancing and takes its absolute value in seconds. Position 11 leads to position 0. Zero holds the train at the current block. The generated layouts normally use crossovers every third position, but the evaluator accepts them anywhere.

Edits take effect together before each batch. The score is elapsed seconds on first reaching the destination, including zero for an arrival at the departure block. A hold before arrival or a route that repeats without arriving gives −1. The display reserves whole 15-second timetable slots, rounding up once at the end and preserving −1. For example, two eight-second moves require two slots. Arrival at a held destination still counts.

## Changing work

Ordinary traffic has four quiet periods of seven batches each. Each period revisits passenger trips between station tracks. Short two-batch freight planning sessions between periods switch to other loops, consider any block pair, and revise several exits. The passenger plan may be reused after the interruption. During adverse commissioning each batch revises 20 to 36 exits across the exhibit and samples distinct trips from all loops. Frequent changes and scattered origins make reuse less predictable.

## Sharing across destinations

The specialist decodes exits into local successors and costs. On the first missing request for a departure it walks until a block repeats, recording the first rounded arrival at every visited block in a dense row. A hold links back to itself. All unvisited destinations keep −1. Successors depend only on the current block and plan, so a repeat can only replay an already explored suffix. Each row gives exactly the result of stopping the same walk separately at each destination.

Each row also records a 24-bit mask of the exits explored, including a hold. The specialist ignores unchanged replacements and unions the changed bits per loop. It clears a cached row if the two masks intersect. If the old walk avoids every edit, induction over its transitions gives the same first visits and termination under the new plan. An affected row is rebuilt only on demand. A gather from the flat table preserves order and duplicates. A missing cell triggers a pass to fill missing rows and a second gather. Earlier result tuples contain only integers.

## Costs and transfer

Setup decodes 96 settings and allocates 2,304 answer cells. An edited loop needs up to 24 mask tests, with 24 cells cleared for each invalid row. Each expansion initializes 24 cells and visits at most 24 blocks. Gathering and checking replies costs linear work in the batch size even on a hit.

In the first two batches of the all-pairs check, each loop forms a single 24-block cycle. All requests are distinct. The check counts 26,496 direct exit reads, the sum of distances 0 through 23 for each of 96 departures. The row algorithm visits 24 blocks per departure, or 2,304 visits by construction. This comparison describes traversal work alone. It excludes setup, row writes and gathering and implies no elapsed-time ratio.

A runtime could let a producer declare a common traversal key and a finite set of output selectors. It could collect the first answer for each selector, track the union of reads and retain the group across unrelated bursts. This requires a selector-independent path and a valid completion rule for unseen selectors. A destination that changes routing violates that assumption. For sparse demand, early arrivals or frequent edits, expanding an entire row can waste work and invalidate answers whose short prefixes never changed. A runtime could start with individual answers and expand only after observing demand for several selectors of one key.
