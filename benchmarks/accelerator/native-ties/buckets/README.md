# Break ties only inside the requested prefix

Build with `python3 -IBS build.py`, then run `python3 -IBS -bb -X dev check.py` with the same CPython. The extension targets standard GIL builds. Use `from _rankbuckets import rank`.

`rank(rows, primary, secondary, limit=None)` takes an exact tuple and two pure callbacks. Each callback must return a single exact type across the call, either int, str or bytes. Supply a nonnegative exact integer or None. A zero limit or an input of at most one row skips both callbacks.

Circular chains retain input order within each primary key. A short prefix can discard a key once enough smaller distinct keys exist. Larger jobs use a temporary hash table. After 48 unsuccessful probes, a stable sort and linear splice join any separated chains. Only tied groups reaching the result require secondary keys, including every member of a tie crossing the cutoff.

Worst-case storage is linear in row count plus key payloads. The number of comparisons is O(n log n). The ordered buffer for tiny requests holds at most 64 entries. Key production, hashing and comparisons can themselves be expensive. A single large tie saves no secondary calls.
