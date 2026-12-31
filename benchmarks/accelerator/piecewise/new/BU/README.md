# Sharing editorial costs on a scholarly series

A press and a scholarly society publish books in order of increasing length. Each volume has one more chapter than its predecessor. Editing takes a fixed number of minutes per chapter, plus one minute per pair of chapters to check terminology. The press pays for the original cover design once and for adapting it on subsequent volumes.

The society pays half the editorial bill up to a per-volume minute cap. The cap is a percentage of the longest book’s estimated editing time, rounded down. The press pays the full rate beyond that limit. All prices are in cents.

For C chapters and E editing minutes per chapter, twice the work is C(C + 2E − 1). Rates divisible by four keep the split exact. This synthetic budget ignores revisions and unused contributions never carry forward. An empty series costs zero. Very large inputs test arithmetic precision.
