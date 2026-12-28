# Library notices with links to a floor map

A library service desk previews shelf labels, anonymous hold slips and
meeting room notices. The printer needs a wrapped label. The kiosk shows
the same text and lets readers tap a location to open the floor map.
A temporary move creates two links, one for the original site and one
for the destination.

Each input contains initial field pairs and a sequence of frames. A frame
provides absolute field replacements and an ordered tuple of print slots.
Replacements take effect first, even on an empty queue. Repeated slots
represent separate copies.

## From a slot to a map link

1. The watched function reads a slot's kind, details and assigned site.
   Shelf details are two inclusive three-digit classification numbers.
   Holds can be queued, in transit or ready. A booking has a title, start
   minute and duration in minutes within the day. Only ready holds need a
   desk lookup. Sites contain a home address and an optional selector for
   an alternate address. Only diverted notices read the alternate field.
2. The first transformation turns the resolved record into a sentence.
   For example, different requests waiting in transit share the same
   status message. The second transformation wraps the sentence at 32
   columns with two spaces of continuation indentation. Location codes
   stay intact.
3. Search scans the actual wrapped strings. A code such as `L3-R04`
   names level three and room 04. Levels use one digit from 1 to 9.
   Stacks, desks and rooms use S, D and R followed by two digits.
   Codes must be bounded by word boundaries. The result for each slot
   is `(text, links)`. Each link contains the start, exclusive end,
   integer level and bay code in match order. Offsets count Unicode
   characters, including the newline and indentation.

For instance, a moved booking can render as

```text
Maps 09:00–09:45 moved from
  L3-R04 to L4-R09.
```

Its links are `((30, 36, 3, "R04"), (40, 46, 4, "R09"))`. Searching
before wrapping would give the wrong tap targets.

## Workloads and checks

Each synthetic stream has 18 previews of 72 jobs plus eight extra labels
for opposite aisle ends. The local queue changes individual holds,
booking durations and occasional diversions. The turnover queue replaces
the job records and shuffles the print order between previews.

The direct path uses a reusable text wrapper and a compiled regular
expression. The integrated path can reuse unchanged reads, equal
intermediate values and matches for repeated text. Changing many slots,
evicting labels from a small cache and materializing links can outweigh
those savings.

`check.py` compares every frame under four accelerator configurations.
Its hand example switches two selectors with identical coordinates and
then moves only the newly selected destination. It also checks duplicate
labels, a field change on an empty queue and exact offsets after wrapping.
