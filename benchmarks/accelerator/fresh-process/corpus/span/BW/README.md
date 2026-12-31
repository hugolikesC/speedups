# Reviewing table widths in benchmark guides

A layout reviewer checks benchmark pages first, then the remaining
documentation. Paths containing bench in any letter case take priority.
Within each category, pages with more distinct incoming links come first,
with ties broken by path. Repeated links and self-links add no priority.

Each value counts columns in a pipe table, in reading order. The header
and alignment row must agree. The scanner handles escaped pipes and skips
fenced code. It can miss tables inside lists and ignores rendered text width.

Requests cover the whole queue, its first 512 guides containing tables,
and rolling groups of eight tables sampled evenly within the remaining
request budget. Duplicate intervals appear once. The queue stops at
65,535 tables, possibly partway through a guide. Results give the fewest,
most and total columns per interval.
