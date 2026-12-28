# Routing print proofs from correction notes

A small print shop reviews six jobs at each desk check. The operator opens the latest correction log and prepares one proof card for each of the six job codes mentioned most often. Repeated mentions affect priority. Each selected job gets just one card.

The input is `((jobs, k, initial), revisions)`. Jobs are in tie order. Choose k from one through the job count. Each revision contains the entire log as bytes and a tuple of absolute field replacements. The initial state and replacements use field and value pairs.

A job field holds the proof version, page count, paper, duplex flag and colour requirement in that order. Job codes must be distinct from the stock fields `plain`, `coated`, `card` and the press fields `mono`, `colour`. Stock is measured in sheets. Each press reports its queue in seconds, with `None` for offline.

## From a revision to proof cards

`words` keeps the job vocabulary fixed across revisions. Codes are distinct case-sensitive ASCII identifiers. Letters, digits and underscores form maximal runs. A leading digit disqualifies the whole run. Ties favour the earlier job in setup order, so a short or empty log fills spare review slots with routine checks. The returned IDs select the job names passed to `watch` in that exact order.

The watched program applies every replacement, even for jobs outside the current selection. An insufficient sheet count produces `hold-stock` without reading either queue. Card stock and colour work require the colour press. Other proofs use the mono press unless it is offline, then try colour. If no suitable press is available, the card shows `hold-press`.

The `then` stage turns those routing facts into a pickup estimate. Mono takes 30 seconds of setup and three seconds per page. Colour takes 60 seconds and six seconds per page. Each printed back adds two seconds. The card rounds the total including queue time up to five-minute slots. For example, nine duplex pages take five sheets and four backs. With 235 seconds in the mono queue, the total is exactly 300 seconds. One additional second changes the estimate from five minutes to ten.

Each reply pairs a job code with its version, paper, sheet count, station or hold reason, and pickup delay in minutes. A hold has no delay estimate. These are independent quotes against the same snapshot. Reviewing a card neither reserves stock nor adds to a queue.

## Reuse and limits

Local revisions edit nearby notes and occasionally change a ticket, stock or queue. Unchanged text can retain word counts. A selected job can reuse its route when its actual fields stay unchanged, even if the order changes. Different jobs with identical routing facts can share the pickup calculation. The turnover stream replaces the log and refreshes several tickets and equipment fields together. Finding text changes, tracking reads and constructing both programs can cost more than a fresh calculation.

The direct path uses byte translation, splitting, a frequency counter and a stable sort. Run `python3 -B -S check.py` with the package on `PYTHONPATH`. It checks a hand-worked sequence and both streams for seeds 1 and 2 against an independent regular expression scan and routing calculation in five accelerator configurations.
