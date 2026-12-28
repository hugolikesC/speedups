# Share a count column when categories always switch together

A log window is flagged when it contains at least eight events from enabled
categories. A category is enabled at severity three or greater unless muted.
The reviewed method can discard windows whose status is settled and index
only categories that receive writes. A remaining cost appears when many
categories follow the same sequence of enable and disable decisions. They
can all change genuinely while representing a single independent switch.

## A test where each batch matters

Divide the catalog into equal groups by category ID modulo the number of
groups. Initially all categories are disabled, some by severity and some by
muting. Each batch toggles every category in one group, visiting groups in
turn. Each group has a pure window containing all its members. Two more
windows contain seven or eight events from the group and fill the remaining
positions from the next group. Every batch changes at least one answer.
Every event belongs to a changing category, so the fixed contribution alone
cannot settle any window.

The following counts follow from the dispatch conditions and loop bounds in
the reviewed code. The two jobs exercise different ways of indexing a log.

| Work | Original categories | Grouped categories |
| --- | ---: | ---: |
| Categories in the short-window job | 255 | 3 |
| Selector bytes translated during folding | 582,930 | 4,590 |
| Changes applied to the packed total | 21,760 | 256 |
| Categories in the long-window job | 256 | 4 |
| Event bytes examined by column counts | 786,432 | 12,288 |
| Changes applied to the packed total | 16,448 | 257 |

The first job has nine windows of 255 events and 256 batches. The fold
translates a rectangle of 2,295 bytes per category except the last, whose
counts follow by subtraction. Both versions also pad, transpose and reduce
the selected bytes. The second job has twelve windows of 256 events and 257
batches. Its longest window rules out folding. The projection counts each
changing category over all 3,072 event bytes after classifying the rows.
Grouping also reduces the projected digit width from two bytes to one.
The original and grouped totals can differ after frequency capping. Their
threshold decisions agree.

## An exact offline transformation

The `coalesce` experiment in `audit.py` resolves each batch by last write,
then compares each final enabled bit with its previous value. It records the
initial bit and the ordered list of commits that flip it. It drops batches
with no effective transitions and records which answer to repeat for every
original position. It assigns a new category ID to each distinct profile and
translates the windows once. Each group needs one switch per recorded flip.

For any prefix of the commits, the current bit is the initial bit toggled
once per flip in that prefix. Equal profiles therefore imply equality of the
bit at every published version. Replacing each event by its group preserves
its contribution individually. Eight occurrences of one enabled group
already suffice, so the projection's cap of eight remains valid after
grouping. Expanding the saved version indices restores all replies in order.
This proof depends on observing batch boundaries only. Per-write publication
or different weights for events within a group would need a separate proof.

The same idea applies to a production planner that checks whether eligible
machines supply enough hours for each order. Machines with the same
availability history can contribute one summed quantity per order. The
planner must use arithmetic wide enough for the combined quantities.

## Where the transformation loses

The experiment reads all original writes, even when replay can use a much
shorter list. For K categories, F batches, W writes and E event bytes it
uses expected O(K + F + W) work for dictionaries, flip lists and version
indices. If any groups merge, it also translates E bytes and stores new
rows. Forming the grouped job and expanding the answers add allocations.
The experiment calls the reviewed implementation on the transformed job,
so its setup still applies. The counts above describe individual operations
and give no elapsed-time comparison.

If every category changes at a different commit, all profiles can be
distinct. The audit checks this with 30, 31 and 256 categories. The row
translation is skipped in that case, but the extra pass and change lists
still cost work and memory. With a large history or little event data this
can dominate the index savings. A practical implementation could track
candidate groups in the existing discovery pass, split a group whenever
only some members flip, and abandon grouping once all groups are singletons.
The method needs a known history. Future switches cannot be assumed equal
during an open-ended live stream.

## Reproduction and coverage

Run `audit.py` with the inspected `trial.py` followed by `improved.py` as
arguments. The audit compares direct evaluation and the reviewed method
with independent scalar definitions. It checks exact nested types, values
and ordering, then checks saved replies again after other jobs. All log
jobs also pass through the grouped representation and answer expansion.

The small exhaustive test covers all 512 sequences of three enabled masks
on three categories. Each sequence uses all 136 histograms of lengths seven,
eight and nine, along with empty, overwritten and restored writes. Other
cases include a single effective commit amid 256 inert batches, changing
categories with distinct histories, settled windows, empty layouts, maximal
color channels, both assembly lane widths and the largest assembly total.
