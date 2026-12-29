# Reuse at either step of an ordered map

A print preview turns a zero-based row number into a page number, then formats a page label. With 25 rows per page, rows 0, 24 and 25 yield Page 1, Page 1 and Page 2. Even a sequence of distinct rows can share the formatting work.

Short requests go directly through two nested maps. From 32 positions onward, the first few positions of each window enable both lookups and contribute their actual answers. The code counts how many times each callback ran. If 16 distinct rows require 16 page calculations and one label, the item lookup saved nothing and the page lookup saved 15 formatting calls. For the rest of that window only the page lookup stays active.

A lookup continues when at least one eighth of its opportunities were hits. Only calls that reached the first stage count as opportunities for the second. The code makes this decision from at most 16 actual positions per window. Window sizes double from 128 to 1,024 positions, absorbing a final tail shorter than 32. This limits checking on long stretches of unique data while giving later repetitions a chance to change the decision.

Each stage has separate dictionaries for exact integers, text and bytes. Other types bypass that stage's dictionaries, including booleans, subclasses and unhashable objects. The dictionaries resolve hash collisions within one type. Text and bytes never meet in a comparison. Membership tests use keys alone, so a false or opaque result works like any other.

One position finishes before the next starts. A callback raising StopIteration can end a map early, so each output length is checked immediately and a short result raises RuntimeError. Other exceptions propagate.

Each stage clears its dictionaries before inserting a 4,097th key. The output list and returned tuple require space proportional to input length. Cheap callbacks may cost less than checking the dictionaries. A repetitive window opening can precede many unique values, and a repeat pattern entirely between samples can go unseen.
