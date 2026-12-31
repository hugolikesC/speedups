# Reading small workflow batches without spare capacity

A cursor reads the three arrays without copying the input. It accepts only JSON whitespace between tokens. A minus sign must touch its digits. Zero can have either sign and cannot have a second digit. Each decimal prefix must fit its field limit. Before multiplication by ten, the value is at most 10¹⁵, so the next step fits in a signed 64-bit integer.

For a single state the reader defers allocating both output slices until the entire document passes. It also reads the first query before allocating pair storage. An empty query list produces a nonnil slice with zero capacity.

For longer arrays the reader counts commas or opening brackets, checks size limits and minimum encoding lengths, then validates every field and delimiter. These extra scans keep capacities exact even with heavy padding. Work is linear in input bytes. Malformed documents may cause bounded allocations before rejection. Only this fixed numeric schema is supported.
