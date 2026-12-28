# First-use replay with optional field tracking

Each job starts empty. The first frame applies its replacements and computes the requested answers. There is no calibration pass. A later frame with equal ordered items and no effective field change can return the preceding tuple, including a ranked reply. If the ordered final values match after recomputation, the earlier ranking also remains valid.

## When to build a table

Batches shorter than 16 use direct evaluation unless replay already settled them. For larger batches, a repeated middle key suggests overlap with the preceding work. If fields are unchanged, the preceding items and final values can seed a lookup table. Two or more duplicate occurrences among the first 16 items also justify trying a table within a batch.

These samples only choose a method. A lookup must match the full integer key. A missing key triggers a pass that fills all gaps from real requests before gathering values in order. A changed field invalidates untracked work. Reordered or repeated items still occupy distinct output positions.

## When to track changes

If a layout of at least 16 items recurs with edits to at most a third of the fields and another frame remains, the job can start recording the keys that read each field. It evaluates each distinct key against the updated fields during this step. No subscriptions are built for the first frame or solely for an exact replay.

Later replacements take effect together. Keys subscribed to any changed field are evaluated again. For every other key the old sequence of reads is still valid. Determinism gives the same next read after each unchanged response, even for branches. Re-evaluation records new reads even if the projected output stays equal. Subscriptions left over from earlier branches can only add work.

If no projected value changes, the old reply survives. If at least half the distinct keys need attention, the job repairs them once without further subscriptions and disables tracking until the layout changes. A new layout always discards the old subscriptions.

## Costs and limits

Equality and membership probes can scan a full tuple. With ordinary hash costs, table creation and gathering take linear work plus the callback costs. Single winners use the first maximum. An all-equal batch takes its earliest positions. Other rankings use a stable descending sort in O(n log n) time for n positions.

A common middle key can trigger a table for otherwise unrelated batches. Late duplicate clusters may go undetected. A single widely read field can waste the tracking setup, while even a small effective edit may require a full gather and sort. The table can grow to all distinct keys seen during unchanged field state. Subscription storage can grow to the number of different key and field pairs read on the current layout. All reusable state belongs to one call.
