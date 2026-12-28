# Cache repeated work on borrowed blocks

A dispatcher often already has a stable view of each block and a small integer such as a page number. Use the number to choose a slot and the **live view object's identity** to verify a hit. This avoids key serialization, payload hashes and content comparisons. A weak reference lets the caller drop a large backing buffer even if its last result is still cached.

## Contract

Use one `Memo(fn)` per fixed, pure, non-reentrant operation. Call `memo(hint, view)` sequentially in input order. Hints are machine-sized integers and may collide or be reused across revisions. Views are weak-referenceable, contiguous one-dimensional unsigned-byte memoryviews of immutable bytes. Keep them valid and unchanged during use. A read-only alias of mutable storage is unsafe. Results must be bounded, immutable, independent of the hint, and unable to retain the view or its owner. Reusing the result must be observationally equivalent to recomputing it. Include changed parameters by starting a new memo.

Every miss computes the original function once. Every hit requires `slot.live() is view`, so even a recycled address or a different revision with the same hint cannot substitute an answer. A dead reference yields `None`. Recreating views of identical bytes sacrifices reuse.

## Admission and costs

Choose a positive integer slot count S and nonnegative integer window W, defaulting to 8 and 32. Blocks below 64 bytes bypass lookup by default. Each other call takes one integer remainder, resident token lookup and identity check. A hit clears the challenger and protects the resident. On a maintained miss, fill an empty or expired slot immediately. Otherwise stage a weak reference to the challenger. A second matching challenge consumes protection if present, or replaces an unprotected resident. Both decisions clear the challenger. Competition is local to a slot. The admission schedule is shared across slots.

After W consecutive maintained misses, suspend **writes on misses** for the next 3W eligible calls. Keep probing residents. A hit restarts admission immediately. Tiny calls leave the schedule unchanged. Set `window=0` to admit continuously.

For H hits, M eligible misses and D maintained misses, with W positive,

```
4D <= M + 3W(H + 1).
```

Split at hits. A run of m misses contributes exactly W⌊m/(4W)⌋ + min(m mod 4W, W) maintained misses. Each full cycle contributes zero to 4D − M, each remainder at most 3W. Runs of W misses attain equality. This bounds maintenance even on a stream of distinct blocks. Reads still cost one probe per eligible call.

The event counts give D = fill + stage + veto + replace. There are D − fill challenger checks, fill + stage weak-reference requests and fill + replace result writes. Each veto or replacement consumes a distinct prior stage, so together they cost at most ⌊(D − fill)/2⌋ events. Vetoes also consume distinct hits. Allow constant bookkeeping per decision, including a length test, schedule counters, slot updates, releases and a diagnostic event assignment. Setup allocates S slots. At rest the table holds at most S results and 2S weak references, including expired ones. No input bytes are copied or pinned by these keys.

Break-even requires the sum of skipped callback costs to exceed setup, dispatch and maintenance overhead. For equal-cost calls with mean overhead c per input including setup, a hit fraction h needs callback cost above c/h. If stable views would need building solely for this optimization, include one view header and its ownership cost per retained block. Prefer direct evaluation when reuse or work per block is small.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory on CPython 3.10+. Each policy starts empty. Checks compare every ordered batch with direct evaluation. The fixtures supply the same prebuilt views to all policies. Input preparation for the three applications uses 104, 72 and 16 distinct 1 KiB views respectively.

| Subproblem | Direct calls | Memo calls | Content LRU calls | Hits | Fill / stage / veto / replace |
|---|---:|---:|---:|---:|---:|
| Document line breaks during browsing and scans | 200 | 104 | 200 | 96 | 8 / 96 / 0 / 0 |
| Mean gray level of revisited image tiles | 328 | 72 | 136 | 256 | 8 / 64 / 0 / 0 |
| Net cents from signed 32-bit columns across revisions | 400 | 40 | 16 | 360 | 8 / 16 / 8 / 8 |

Each callback consumes one block. Both eight-entry content LRUs have the same call counts here. One keys on views directly. The other materializes byte keys, copying 200, 328 and 400 KiB respectively. Both submit one key per input. Internal hashing and equality work depends on the runtime. The experiment reports logical callback bytes and explicit key copies, without inferring elapsed speed.

## Failure cases and controls

* After A,A, send 16 colliding groups Bᵢ,Bᵢ,A with distinct Bᵢ. A two-touch challenger without protection takes 49 calls out of 50. Protection takes 33 because every returning A renews its protection. Content LRU takes 17.
* Two other alternating tags behind a stale resident can starve forever. On hints 0, 8, 16 the memo takes 129/130 calls. For known strides, routing by `i ^ (i >> 3)` adds a shift and XOR and brings this example to 3/130. Other strides can still collide.
* A 256-block scan makes 256 calls and 64 weak-reference requests versus 256 requests with continuous admission. After 32 cold blocks, 96 repeats of the first block are all hits. If those repeats instead use a new block, all 96 miss. Continuous admission takes 34/128 calls on that trace versus 128/128 with the pause.
* Fresh wrappers over eight repeated blocks force 256/256 calls versus 8 for content LRU. Tiny blocks bypass all 64 lookups in the short-block case, losing reuse too.

This combines familiar direct-mapped caches, weak references, two-touch admission, second-chance reference bits and backoff. The comparisons draw on standard LRU memoization. No novelty claim is intended.
