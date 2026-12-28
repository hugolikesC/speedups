# Share work across programs that read the same ordered pieces

A producer already knows which records changed or moved. Give it one document of immutable byte strings. Several consumers in the same Python process can share a parse, derive different values and keep aggregate answers current. Each consumer receives a complete result. The retained work is limited by an explicit entry budget.

The example uses one order line per piece. Two consumers want total units and total charge in cents. A caller that needs both can request them together.

```python
from operator import add
from shared import Store

s = Store(max_entries=4096)

def parse(piece):
    units, cents = piece.split(b",")
    return int(units), int(cents)

row = s.map("order-line/csv@1", parse)
units = s.map("quantity@1", lambda r: r[0], row)
cost = s.map("charge/cents@1", lambda r: r[0] * r[1], row)
quantity = s.reduce("total-quantity@1", units, add, 0)
charge = s.reduce("total-charge@1", cost, add, 0)

doc = s.document([b"2,20", b"3,30", b"4,10"])
before = doc.fork()
assert doc.results(quantity, charge) == (9, 170)
doc.replace(1, 2, [b"5,30"])
assert doc.results(charge, quantity, charge) == (230, 11, 230)
doc.move(0, 1, 2)
assert tuple(doc) == (b"5,30", b"4,10", b"2,20")
assert before.results(charge) == (170,)
```

## Contracts

- `s.map(name, function, parent=None)` creates a unary operation. The first map receives one complete bytes piece. A later map receives its parent's answer for the same piece. Consumers share a stage by using the same handle.
- `s.reduce(name, source, merge, empty)` requires a map in this store. Its merge must be associative on the possible outputs, with the supplied two-sided identity. Commutativity is unnecessary. For example, mapping each piece to a one-element tuple and merging by tuple concatenation preserves order. Floating-point addition generally fails exact associativity.
- Choose a nonempty string name for every live operation. Put the version and relevant options in it. Changing a rule, dependency or setting requires a fresh operation. Handles identify registrations within one store. Registering the same name again while its handle is live fails, even for the same callable. Once the handle and all dependent handles are gone, reusing the name gets a fresh identity. Names do not authorize reuse across processes, restarts or stores.
- Use pure deterministic callbacks. Equal piece bytes must be interchangeable regardless of identity or position. Map outputs and summaries must be immutable and safe to share. The store never compares, hashes or inspects them. A callback error propagates. Completed pure subresults can remain cached. Keep the store on one caller at a time and avoid reentry.
- `s.document(pieces)` takes an iterable of plain bytes objects. `len(doc)` counts pieces. `doc.replace(start, stop, pieces)` replaces a half-open range of piece indices. Omit the pieces or pass an empty iterable to delete. `doc.move(start, stop, dest)` inserts the range at the index in the sequence **after removal**. Offsets are exact nonnegative integers. Input validation precedes changing the root. Both mutators return `None`.
- `doc.results(*reductions)` returns a tuple in request order. Repeated handles are valid. No requests gives `()`. An empty document yields each requested identity. One empty byte string still counts as one piece and goes through the map.
- A fork starts at the same immutable root and can be edited independently. Iteration reads the root current when the iterator was created. Retaining a fork or iterator can therefore keep old pieces alive.

## What gets reused

Live leaves are interned by exact bytes equality. A dictionary hash only locates candidates. A branch is interned by its ordered child identities, so reversing children cannot silently return the original answer. Splits and joins rebuild balanced AVL paths. A same-length patch preserves the topology, replacing just the affected paths. Unchanged nodes retain their identities. By induction on the tree, the cached map results describe the same piece and the cached reduction describes the same sequence under the same operation. Associativity makes the answer independent of tree shape.

The engine follows missing reductions together. On one leaf it evaluates a shared map prefix once, even when global retention is disabled. A single shared least-recently-used cache holds map and branch answers. `Store(max_entries=65536)` is the default. A zero budget disables this cache. `s.stats` reports hits, misses, evictions and current entries. Hits and misses count global cache lookups, excluding the temporary shared values at a leaf. `s.clear()` drops all result entries and resets counters while leaving the documents and handles usable.

Live documents hold their tree nodes. Interning tables hold nodes and operation handles weakly. Cache keys use detached identity tokens, so retaining a key cannot keep an entire deleted subtree or callback alive. Expired identities can leave entries that age out normally. A piece reintroduced after all of its nodes have died can require fresh work. Cached answers themselves can hold bytes or other large objects. The entry budget leaves total byte usage dependent on the cached answers. Python container and allocator capacity can also outlast the peak live set.

## Costs and limits

For n pieces, building the tree takes expected linear work plus hashing and comparing incoming bytes. Forking is constant work. Moving a range takes logarithmic structural work. Inserting k pieces or patching the same number takes expected O(k + log n) structural work plus incoming bytes and reclamation of discarded nodes. With enough cache space, a one-piece change can require a new map chain and only logarithmically many merges per reduction. A hot root takes one lookup. Cold requests or capacity pressure can require a full traversal.

The work check uses 4,096 distinct pieces and two reductions over one shared parse with a 65,536-entry budget. The following counts are checked exactly.

| Change | Parse calls | Merges per reduction |
| --- | ---: | ---: |
| First request | 4,096 | 4,095 |
| Identical request | 0 | 0 |
| One new piece | 1 | 12 |
| Aligned move of 1,024 pieces | 0 | 3 |
| Empty or identical patch | 0 | 0 |

These counts concern one tree shape. They exclude the cost of maintaining identities, copying output values, searching the cache and rebuilding paths. Large tuple concatenations in this check expose order mistakes and can copy a great deal of data. Small fixed-size summaries are usually a better fit.

If the producer has only an unrelated complete snapshot, discovering what changed may require reading every byte. A direct scan or a fused pass can win whenever discovery, maintenance and uncached computation together cost at least as much. Sampling can help choose a strategy. It cannot certify equality. When pieces cut across logical records, either preserve the record boundaries upstream or carry enough context in the summary for an exact merge.

## Check

From this directory use Python 3.10 or later and the standard library.

```sh
python3 -I -B -S -bb check.py
```

The checker also exercises noncommutative affine composition, arbitrary moves and replacements, unrelated documents in one store, cold and tiny caches, opaque answers, validation, callback failures and object lifetimes. It collects no timings.
