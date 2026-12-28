# Delayed dependency indexing across short scans

A stream can revisit two expensive keys after passing hundreds of unrelated ones. An entry-by-entry eviction policy can lose both before their next use. This implementation checks the whole current frame for overlap before opening slots. It budgets eviction work by excess demand and limits how much one scan can age the cache.

## Startup and exactness

The first frame that starts empty and fits uses one pass over distinct keys. The two working dictionaries become the source and post caches. At zero capacity both are temporary. Larger frames reserve slots first, rotating the starting point when only part of the frame fits. Only admitted watched keys pay to record reads.

The transferable optimization is to defer the reverse index until a key returns and some field has actually changed. Until then the cache holds the last observed value of each field read by that key. Matching observations force a deterministic callback down the same path. A first different read would require a difference in an earlier reply or in one of those recorded fields.

On validation the stream links the key to the fields it read, recomputing first on mismatch. Later edits mark linked users dirty. Dirty keys stay resident until retirement or their next request, when recomputation replaces all old links. No-op edits leave the index untouched. Multiple edits can conservatively cause a recomputation even if the original values return.

The source cache holds final integers. Its misses share post results by exact intermediate integer. Expanding by input position restores duplicates. Maximum selection, stable heap selection and stable descending sort all take positions in increasing order, so earlier positions win ties.

## Retirement and limits

Each cache independently accumulates the number of distinct keys by which the union of residents and requests exceeds capacity C. At max(1, floor(C/4)) it resets this count and advances one step, at most once per frame. Every second step it drops keys without a cross-frame encounter in the current or preceding six-step generation. A generation closes after including that step's encounters. Empty and fitting frames cause no aging.

The eight-slot check warms two keys twice, then revisits both every fourth scan for five returns. Each scan also brings 32 fresh keys. Both remain indexed and valid throughout those returns and are gone after twelve more disjoint scans. These checks establish retention on this trace. A new key can miss admission repeatedly, and a phase change can leave all slots committed to obsolete work. Even dirty hits renew protection.

## Cost

With ordinary hash distribution, a frame of n positions takes expected linear dictionary work plus callbacks, edits, affected reverse links, read logging and dependencies checked or replaced. Retirement costs O(C) plus discarded edges, spread over at least two batches of excess demand. Ranking adds O(n) for one winner, O(n log k) for a small heap or O(n log n) for sorting. Cheap unique callbacks and broad edits can make bookkeeping dominate.

Copying F fields costs O(F). Persistent logical storage is O(F + C + D) for D recorded dependencies, at most C times F. Python containers can retain peak allocation. Frame temporaries use O(n + C) slots apart from callback work and dependency storage. Integer operations and storage also depend on bit length.
