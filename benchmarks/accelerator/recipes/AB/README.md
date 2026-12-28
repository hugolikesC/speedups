# Choose scene changes for the next technical rehearsal

A repertory theatre uses the same wagons and hanging backdrops in several productions. The stage manager has time to drill k cues. A cue's priority is the number of seconds its changeover needs beyond the window in the script. Negative values mean time to spare. Each report returns k pairs of cue number and signed overrun, largest overrun first. Earlier cue numbers break ties. The generated measurements use five-second increments, so equal priorities are common.

## Reading the cue sheet

The payload pairs a setup tuple with a sequence of reports. The setup holds four values in order.

* Each piece has a pair of removal and installation times in seconds.
* Each plan names four piece IDs in order. One crew rolls a wagon off and another on. At the same time the fly crew raises one backdrop and lowers another. Each crew performs its two moves in sequence. The slower crew determines when the change ends.
* Each cue gives a plan ID and the seconds available. Several cues can call for the same plan with different windows.
* The list length k is between one and the number of cues inclusive.

IDs are zero-based positions in fixed tables. Each report replaces both times of each named piece once, with all replacements effective together. Use valid IDs and nonnegative integer seconds with crew totals that fit signed 64-bit integers. An empty report reads the current list. The local stream remeasures one or two pieces per report after the initial list. The turnover stream models a new crew or stage setup affecting many pieces.

## From a measurement to a priority

The ordinary implementation recalculates each plan once per report and uses a heap to select from the cue scores in sheet order. The integrated version gives each time a graph input shared across plans. Two additions and a maximum produce each plan's duration. If the deck crew saves five seconds while the fly crew still finishes last, the plan's duration stays the same.

A table built from the cue sheet connects each plan to its cues. Only changed durations generate score replacements. Every cue belongs to one plan, so a batch can update it at most once. The ranking keeps the scores for the whole sheet and returns the leading IDs. Looking up their current durations and windows supplies the reported margins.

Building the graph, cue lists and ranking costs work up front. Comparing plan outputs can still scan every plan, and broad changes can reach almost every cue and force a fresh selection. The independent checks compare complete replies because the explicit graph and ranking use their own update rules across accelerator settings.
