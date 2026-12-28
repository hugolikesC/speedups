# Sparse questions with exact invalidation

This experimental C engine combines [D's stable storage](../D/README.md)
with [E's reverse dependencies](../E/README.md). It implements the
[checked native API](../../../../../docs/fastqueries.md). Call
`make(initial, count, compute)`, then `engine.apply(edits, requests)` or
`engine.clear()`. A large range of question numbers can have a small
working set. Two inputs with similar indices never invalidate each
other's readers merely because their indices collide.

## Build and check

Run from this directory using regular GIL-enabled CPython 3.10 or newer,
the main interpreter, matching headers and a C11 compiler on macOS or
Linux. Load only trusted binaries built for your interpreter.

```sh
work=$(mktemp -d)
cp queries.c ../../masked/build.py "$work/"
lib=$(python3 -I -B -S "$work/build.py" "$work/out")
python3 -I -B -S -bb check.py "$lib"
python3 -I -B -S -bb ../../audit/check.py --module "$lib"
```

The build stays in the temporary directory. The local check compares each
ordered tuple and the multiset of computed questions against an independent
oracle that reconstructs all current values and transitive input sets.
It exercises index growth inside a parent computation, dense promotion,
IDs near `sys.maxsize`, overlapping totals, route changes with tied answers,
edits without requests, depth, failures, callback revocation and collection.

## How it works

* Each visited question gets a stable cell. Blocks double from one cell to
  64, then grow by 64. A linear-probing index compares full integer IDs
  and grows near two-thirds occupancy. It switches to direct indexing when
  the possible count fits in twice the proposed number of sparse slots.
  Only index entries move. Active frames and dependency links remain valid.
* Each input or child can list all current readers. During a miss one bit
  per active depth on each source suppresses repeated reads. The engine
  stages the dependencies and links them after successful computation,
  when the edge array has its final address. Each edge has a backlink for
  constant-time removal. Input-free subtrees still count toward depth 24.
* A changed input invalidates its readers recursively. Unlinking each
  answer from all its sources first prevents a second visit at a shared
  ancestor. Any still-cached path has the same direct reads and children,
  so determinism preserves the answer. Switching branches replaces the
  dependency set even when the result stays equal. This checks actual
  dependencies, without trying to prove which edits preserve the value.

## Costs and limits

For I inputs, U distinct questions visited since reset and L current
dependency edges, tracking takes O(I + U + L) space plus scalar storage.
On a typical 64-bit build a cell is 88 bytes including two edges. A
direct index uses eight bytes per possible question, a sparse slot 16.
Both indexes are O(U) when nonempty by the growth rule. After the first
input read, a directory holds one pointer per 16 inputs. Only touched
groups allocate a 256-byte subscriber page. Cells and pages persist
until clear or computation failure. Invalidation frees answers and
overflow edges. A batch also needs space linear in its request count.

Construction copies the inputs. Sparse lookups take expected amortized
constant time for well-distributed IDs. Deliberate clustering can make
a probe linear and a rebuild quadratic. Direct lookups are constant
time. Besides edits, checks, scalar comparisons, requests and callback
work, invalidation pays for each removed edge once. Dense changes and
high fan-out can still touch the entire graph. Clearing visits allocated
cells and the input page directory. No speed advantage is assumed.

Use one caller at a time and a pure synchronous callback. Do not retain
callbacks or catch their errors. Validation precedes edits. If computation
fails, committed inputs remain and the whole cache is dropped. Counts
through `sys.maxsize` are supported subject to actual allocation limits.
