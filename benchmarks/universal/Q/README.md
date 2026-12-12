# In-memory logs, icons and manifests

`cases(seed)` yields three tuples of the form `(name, fn, make_items, key)`. Each factory rebuilds a list of synthetic records for the same seed. Run the operation once per row in order to get the reference answers. A fresh dictionary may reuse an answer for the same key within that batch. With `key=None`, the whole row is the key. Use a new list for each timed trial so earlier dictionary lookups cannot leave cached hashes on the inputs.

| Workload | Rows | Distinct keys | Operation |
| --- | ---: | ---: | --- |
| `q-http-status` | 2,048 | 1,992 | Read the first digit of a valid three-digit HTTP status in an access log. |
| `q-icons` | 384 | 48 | Count pixels in 16 brightness bins for a 16 × 16 binary grayscale image. |
| `q-manifests` | 768 | 496 | Read a JSON package inventory and report excess bytes and the largest file when over budget. |

Eight log pages overlap by eight rows at each boundary. Many rows share a status class even though their contents differ. Hashing the full line can cost more than reading a byte.

The icon inventory contains fresh byte copies of 48 designs, with eight common designs appearing more often. An exact match can save a full pixel scan. The reader expects the specific generated P5 header format.

Each of 24 hosts has eight global packages, eight shared with three other hosts and sixteen local ones. The input dictionaries are unhashable. The projection uses both the manifest text and the byte budget. The same package can produce different answers under the two budgets. An in-budget result is `None`, which is a valid reusable answer. Ties for largest file use the first entry in the manifest.

## Check locally

Run `python3 -B check.py` with Python 3.10 or later. The check compares direct execution and dictionary reuse to independent calculations. It also checks fresh input identities, seed replay, unmodified inputs, immutable results and key counts. The size estimate counts shared labels repeatedly. All data is generated in memory and no fixture files are needed.
