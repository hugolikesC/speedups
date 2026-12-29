# Reusing intermediate values in one pass

Suppose each panel ticket has a unique serial and a wood name. A first function extracts the wood name in lowercase. A second builds the printable label. The tickets `001 oak`, `002 MAPLE`, `003 Oak` and `004 oak` need four labels in that order. The first oak label serves all three oak tickets.

`run(prepare, finish, items)` calls `prepare` on each item and resolves its answer before moving on. It assumes pure callbacks and immutable values. It saves the most recent eligible intermediate and answer for runs of equal values. For longer gaps, three dictionaries map exact integer, text and bytes keys to positions in the output list. Separate dictionaries avoid comparisons between text and bytes. All other intermediates, including booleans and subclasses, go straight to `finish`. Answers can be unhashable or `None`.

## Detecting late repeats

Each change of eligible value probes its dictionary. Initially, and after each dictionary hit, the next 32 misses are saved. A run of adjacent repeats needs no new entries and consumes no allowance. After 32 misses the method keeps checking every change but saves only a sample. A hit on a sample restores full admission.

In the sparse phase, five gaps of eight misses and three of seven span 61 changes. This avoids always sampling the same positions in short cycles. Suppose one key starts recurring every 15 changes among fresh values. As long as sampling continues without a reset, the key visits every phase modulo 61 because 15 and 61 are coprime. It must be saved within 61 occurrences. The same argument holds for every period from 2 through 60. A short burst or a period of 61 can escape sampling.

## Costs and limits

The dictionaries hold at most 4,095 keys in total. One more key can reside in the run shortcut. When a new entry needs room, the dictionaries are cleared together. This can discard useful entries. The limit counts keys, so large values can still consume substantial memory. Each call starts fresh.

The method helps most when repeated values save costly work in `finish`. It always pays for `prepare`. Short jobs, cheap callbacks, mostly distinct values and many hash collisions can make the extra checks and storage costly. Callback errors propagate in order, with `StopIteration` converted to `RuntimeError`.

Run `python3 -B -S -bb check.py` for the assertions.
