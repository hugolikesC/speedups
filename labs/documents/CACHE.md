# Persistent document blocks

Use [SQLiteCache](cache.py) when a deterministic operation can reuse exact
byte results across runs. Choose a namespace that identifies the operation,
its version and all settings that affect the answer. Change the namespace
when any of them changes.

Run this example from `documents/` with Python 3.10 or newer. It reopens a
temporary database to check persistence.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from cache import SQLiteCache

ns = b"ascii-uppercase/v1"
with TemporaryDirectory() as folder:
    path = Path(folder) / "blocks.sqlite"
    with SQLiteCache(path) as cache:
        cache.put_many(ns, {b"report": b"REPORT", b"": b""})
    with SQLiteCache(path) as cache:
        hits = cache.get_many(ns, [b"report", b"missing", b""])
        assert hits == {b"report": b"REPORT", b"": b""}
```

Use a persistent path in a private directory for longer retention.
`reuse.process` accepts this handle as its `cache` argument.

* **Exactness.** Namespace, input and output are bytes. The first 16 bytes
  of SHA-256 narrow the search. The primary key also contains the full
  namespace and input. A read checks each returned input against the
  requested bytes, including when two digests coincide.
* **Atomicity.** Each read sees one snapshot, including requests spanning
  multiple SQL batches. Each write commits as a unit. Repeating a value is
  harmless. A different value for an existing key raises `CacheConflict`
  and rolls back the entire batch.
* **Concurrency.** A lock serializes calls on one handle. Open a fresh
  handle in each process. SQLite serializes writers with a 30 second lock
  timeout. Two callers can both compute the same miss before either writes.
  Database errors propagate to the caller.
* **Privacy and limits.** Inputs and outputs are stored in plaintext.
  Protect the database, any SQLite sidecar files and backups. Namespaces
  share one file and give no access isolation. There is no eviction or
  storage limit. Hashing, SQL and disk access can outweigh savings on cheap
  operations. A caller still needs to ensure that its block results combine
  correctly.

Run the checks and optional local index comparison from `documents/`.

```sh
python3 -B test_cache.py
python3 -B test_cache.py --compare-indexes
```

The comparison uses separate temporary databases, the five synthetic
revision histories and CDC sizes 1024, 2048 and 4096 bytes. It seeds the
first revision only, verifies every lookup, then reports median process CPU
microseconds per revision read across five samples, each covering three
passes. The two columns cover the seeded namespace and an empty namespace.
The comparison excludes setup, writes, chunking and transformation. Results
depend on the processor, Python build and SQLite build.
