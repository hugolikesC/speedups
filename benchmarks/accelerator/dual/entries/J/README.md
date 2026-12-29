# Sharing work at either step of a map

`run(prepare, finish, items)` returns one value per position. For example, a shelf list can group eight records per tray with `prepare(x) = x // 8` and print the one-based tray name with `finish`. Records 16 and 17 both need the text "Tray 3". Reusing a name can help even if every record ID differs.

The first table maps an item directly to its final answer. The second maps a prepared value to its finished answer. In each block of up to 1024 positions the first 4 to 24 available positions use both tables. Those are real computations whose results go into the reply. A hit enables that table for the rest of the block. Without hits the remaining positions use ordinary nested maps. Batches below 16 positions use direct mapping throughout.

Each stage starts with one dictionary for the first eligible type. The common path checks the exact type against the last eligible type. Switching among integers, text and bytes adds a separate dictionary for each type encountered. Thus the table never compares bytes with text. Booleans, subclasses and arbitrary objects bypass lookup at the stage where they occur. Even their types are checked by identity before any dictionary access. Stored answers can be unhashable or false.

Each position finishes before the next starts. A hit can replace that work because both functions are pure and the key matches in type and value. A short map result signals a callback raising `StopIteration`. The code raises `RuntimeError` before consuming another position. Other exceptions, including callback `KeyError`, propagate directly.

A stage keeps at most 4096 distinct keys across all its types. The next miss at capacity replaces its tables. All state is local to the call. Repetition after a quiet prefix can be missed, and a few early hits can encourage wasteful caching. Cheap callbacks and frequent type switches may favor direct mapping.

Run `python3 -B -S -bb check.py` for independent comparisons, error order, hostile objects and table rollover.
