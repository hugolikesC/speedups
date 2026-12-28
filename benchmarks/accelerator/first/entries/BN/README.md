# Expire each cached result at its first relevant edit

A job already contains the field replacements. The processor looks ahead at those edits to find how long a result can be reused. It stores one expiry per source key even when the score reads several changing fields.

## First use

A window covers at most 32 frames. The first frame's edits take effect immediately. Planning inspects at most 31 later edit lists and 64 replacement pairs. It stops before a frame that exceeds this budget or replaces more than half the fields. It never scores future items. These limits bound the work before the first batch and allow a fresh start on broad changes.

For an isolated frame, the processor skips the result tables unless there are at least 12 items and fewer than 10 distinct keys in the first 12. That sample only affects the choice to cache. In longer windows it caches both the final integer for each item and the post result for each raw score.

## Why reuse is safe

Within a window, a field that actually changes has a list of values and the frame where each value stops applying. The first read of a changing field advances its list to the current frame. The value stays in a dictionary for repeated reads during that call. Fields with no remaining changes stay there for the rest of the window.

For example, a score reads a selector that changes at frame 3 and a selected quantity that changes at frame 7. Its next evaluation is due no earlier than frame 3. Until then every read will return the same value, so a deterministic score must take the same branches. The processor removes that key before frame 3 and discovers fresh dependencies only when the item is requested again. This also handles a switch between two quantities that happen to agree. All final field values carry into the next window, including fields that nobody read.

Equal ordered requests with no expirations reuse the last reply. Equal final score vectors preserve the same ranking even after edits. A stable descending sort of positions keeps earlier ties first. A single winner uses the first maximum.

## Costs and limits

With ordinary dictionary costs, planning is linear in the fields at initialization and in frames and edits over the job. Mapping costs linear work in the number of positions plus the callbacks, with one registration per distinct changing name read in a score call and one removal per expired item. Ranking a fresh vector of n positions costs O(n log n) for multiple winners. Beyond the input and replies, storage covers the fields, a bounded edit schedule, distinct items and raw scores in one window, and linear frame workspace.

Cheap callbacks on mostly unique items can cost less to run directly. A misleading prefix can miss later duplication. Frequent changes to a shared selector can invalidate nearly every item. Broad replacements can discard useful work even when values repeat. The schedule assumes a complete job with known edits.
