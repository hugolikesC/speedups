# Reusing two stages on the first batch

Suppose a record such as `A/7` describes a product code and a quantity. Preparation extracts 7. Finishing computes that two cartons of four are needed. A second `A/7` can skip both steps. For `C/7` the code must read the quantity again, but the carton count can come from the earlier answer.

## How the choice is made

Batches below 64 positions go straight through two nested maps. For larger batches, each window of at most 4096 positions starts with empty input and intermediate dictionaries. The window is divided into blocks of up to 1024 positions. Each block starts by resolving about one sixteenth of its positions through both dictionaries, taking at least eight if available. These are the actual answers for that prefix.

For the rest of the block, the input lookup stays on if at least one in sixteen prefix positions skipped preparation. The intermediate lookup needs at least one hit in eight among positions that reached preparation. This higher threshold reflects the smaller saving of skipping only one callback. If neither qualifies, nested maps process the rest of the block without further key handling. The next prefix can pick up a change in repetition.

## Order and correctness

Each dictionary uses the first eligible type it sees in a prefix. Only exact integers, strings and bytes qualify. Other types bypass that lookup. A type identity check before every lookup keeps subclasses, booleans and arbitrary objects out of the dictionaries and separates bytes from text. Python dictionaries resolve hash collisions by value.

A lookup uses `setdefault` with the current position. A returned earlier position points to a finished answer. The current position means the callback is still needed. No later record starts until that output is appended, and failure ends the call. The tables only store positions, so `False`, `None` and unhashable results can all be reused.

A callback raising `StopIteration` in a loop becomes a chained `RuntimeError`. A built-in map can swallow that exception, so each mapped segment checks the expected output length and raises `RuntimeError` on truncation. Other exceptions propagate directly, including callback `KeyError`.

The thresholds are heuristics. A misleading prefix can add unnecessary lookups or hide later reuse. Cheap functions, hash collisions, changes of key type and repeats across window boundaries can reduce the benefit. Each dictionary holds at most one entry per position in the current window. The output list grows with the job and is converted to a tuple.
