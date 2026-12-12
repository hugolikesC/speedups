# One snapshot of Git blob results

`store.py` keeps a local result dictionary across process restarts. It uses the
Python 3.10+ standard library. The caller chooses a dedicated directory, a
namespace for one pure computation and the exact results worth keeping.

```python
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from store import load, save

namespace = sha256(b"example grammar v1").hexdigest()
oid = "a" * 40  # example object ID

with TemporaryDirectory() as temporary:
    directory = Path(temporary) / "history"
    assert load(directory, namespace) == {}
    save(directory, namespace, {oid: ["syntax", 17, None]})
    assert load(directory, namespace)[oid] == ["syntax", 17, None]
```

## Contract

* Supply the namespace as 64 lowercase hex digits. Include every input to
  the computation that the blob ID omits, such as parser versions, result
  schema and options. A path-sensitive answer needs an appropriate key
  design outside this store.
* Pass an ordinary dictionary with full 40- or 64-digit lowercase hex Git
  object IDs. Results are plain Python integers, strings or lists of these
  values, recursively. `None` is allowed inside lists for absent fields,
  including missing syntax error offsets. A top-level result of `None`,
  booleans, tuples, floats, nested dictionaries and subclasses are rejected.
  Sharing and object identity have no meaning on disk.
* `load(directory, namespace)` returns a fresh dictionary. A missing file or
  another namespace with a valid header and checksum yields `{}`. A cold read
  creates nothing.
* `save(directory, namespace, values)` creates missing parent directories
  and replaces the entire previous snapshot, even across namespaces.
  Pass only the new generation. There is no merge or retained history.

## Format and failure behavior

The reserved file is `speedups-history.cache`. Its first line contains
`speedups-history-v1`, the namespace and a lowercase SHA-256 checksum,
separated by one ASCII space and terminated by LF. The digest covers the
version, space, namespace, space and every byte of the following JSON payload.
Python writes UTF-8, using `surrogatepass` to preserve Python strings that
contain surrogate code points. Such exceptional strings need this same
decoder. This format never unpickles objects.

A read checks the header and digest before comparing namespaces. For a
matching namespace it also validates the result shape and rejects duplicate
keys. Invalid inputs, bad headers, incompatible versions, checksum failures
and invalid matching payloads raise `ValueError`. Filesystem errors
propagate. Inspect a rejected file before choosing a fresh cache directory.

A save checks only the existing file's header to recognize this format.
It refuses unknown headers, other versions, directories and symlinks at the
reserved path. It can replace a damaged body under a valid current header.
It writes and closes a temporary file in the same directory, then publishes
with `os.replace`. An ordinary failure before replacement leaves the previous
file in place. A hard crash may leave a temporary file or lose an update.
There is no power-loss durability guarantee.

Use a trusted local directory with one writer. The checksum detects accidental
damage. Anyone able to rewrite the file can forge a fresh checksum, restore an
old snapshot or change paths during access. The store assumes the producer
computed correct answers for the claimed namespace and Git IDs. It reads and
writes whole snapshots in memory and inherits Python's JSON size, recursion
and integer conversion limits.

Run `python3 -B check.py` here for synthetic tests in temporary directories.
They cover round trips, namespace changes, every truncation point and a bit
flip at each byte of one sample, malformed checksummed payloads, path conflicts
and an injected replacement failure.
