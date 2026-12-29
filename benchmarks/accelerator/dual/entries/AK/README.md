# Reusing an entire request or just its final step

A file list rounds sizes up to whole KiB and then formats them. Both
1 byte and 1024 bytes give the same label, "1 KiB". Repeating the same
size can save both operations. Different sizes that round to one value
can share formatting alone.

For fewer than 64 items the two maps run directly. For longer inputs,
a sample of at most 16 items checks for repeated requests. The sample
is hashed only after its exact types are checked. Grouping requires a
separate check that the whole tuple has one exact type among int, str
and bytes. A constant tuple can share one result. Otherwise a dictionary
keeps first occurrences in order within blocks of 4096. A single
itemgetter call can then restore every position from the answers.

The second check works even on mixed or entirely distinct inputs. It
records the position of the first answer for each eligible prepared
value, with separate dictionaries for integers, text and bytes. This
keeps text and bytes apart even on hash collisions. Other types, including
bool and subclasses, bypass lookup. An answer can itself be unhashable,
False or None. The dictionaries clear together before exceeding 4096 keys.

When the first 20 positions of a window produce 16 misses, the remaining
positions use direct nested maps. The next window doubles in size up to
1024. Earlier entries survive the gap so a later recurrence can still
trigger reuse. The sample can overlook repeats, and even successful
lookups can cost more than a cheap final operation.

Each miss completes both steps before the next request. Direct stretches
check their output length to detect a callback ending iteration early.
StopIteration becomes RuntimeError. Other errors, including KeyError,
pass through. All tables belong to one call.
