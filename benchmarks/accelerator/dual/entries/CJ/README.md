# Choose reuse separately for two ordered maps

A warehouse maps shelf numbers to aisle numbers by dividing by 100 and dropping the remainder, then formats each aisle label. Shelves 217, 205, 914 and 210 give labels A2, A2, A9 and A2. Even with four different shelf numbers, the formatter has only two different arguments.

## Choosing the remainder of a region

Batches below 32 items use two nested maps directly. For larger batches the first eight positions use both lookup tables. Each position produces its actual answer before the next preparation begins. The outer table maps an input to its final answer. On a miss, the inner table maps the prepared value to its final answer.

The algorithm counts how often each callback actually ran in this prefix. If input reuse skipped at least a quarter of preparations, both tables stay active for the rest of the region. Otherwise, if the inner table skipped at least a quarter of the finishes it received, only that table stays active. In all other cases two direct maps handle the remainder. Every full region has sixteen times its prefix length. Prefixes double up to 256 positions, so later regions can reconsider the choice as the data changes.

## Guarantees and limits

Each stage keeps separate dictionaries for exact integers, strings and bytes. Checking types by identity excludes subclasses without invoking custom equality. Separate tables keep text and bytes apart even on hash collisions. Other keys bypass that stage. Membership tests avoid inspecting results, so false values and unhashable results are safe. A stage clears its tables before inserting a new key beyond 4096 entries. All tables are local to one call.

Nested maps run in position order. The length check after each segment detects early termination from a callback raising StopIteration and raises RuntimeError before another position can run. Other exceptions propagate directly.

The thresholds are heuristics. A prefix of unique items can hide a repetitive remainder, and the reverse can leave the tables active for many misses. Cheap callbacks, frequent type switches, hash collisions and repeated eviction can favor the direct path.
