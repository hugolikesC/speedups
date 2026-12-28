# Buying a single index during an unfinished search

**This is a niche result with a transferable guarantee.** The signed balance can cut substantial work on a reused immutable version. It can also buy just as interest ends or protect an obsolete expensive index. I found no violation of the stated cumulative bounds. They compare one-slot strategies under a specific cost model and allow large losses to direct service.

## Attack with cheap, exact prices

On two 42-item signal versions, ask for width 34 with starts cycling through 0 to 8. Each query costs 34 direct or 2 indexed and each purchase costs 128 including retirement. From an empty slot, the fourth request buys. The original gate on 80 requests to A costs 384 versus 2,720 direct. Stopping at four costs 232 versus 136. Start with four A requests, then repeat eight B and eight A requests 16 times. Each switch buys on the final request of its run. The gate uses 12,008 slots versus 8,840 direct and 4,744 offline. This loss occurs even when discovering costs requires no input scan.

## Transfer to display positions

A catalog view orders the IDs 0 through n−1 by a permutation. A request names an immutable version and an item and returns its zero-based display position. A search needs d = position + 1 probes. Its exact price would reveal the answer. Building the inverse reads n IDs, initializes n entries, writes n positions and eventually retires n entries, giving price b = 4n. A lookup costs one read.

**Use the remaining admission threshold as a probe limit.** This works for any interruptible direct method with integer d ≥ 1, a one-probe indexed answer, cheap known lifetime price, and an observable completion after each probe. Retain the original unique version and one-slot requirements. Interrupted prefixes must be safely discardable. A completed negative answer counts as completion.

* On a resident request read the index. Even when d = 1 the cost and balance match the original rule.
* For signed balance t set k = b − t, except when t is positive and backs a different key, when k = b + t. This is the exact demand needed to purchase.
* Try at most k direct probes. Completion gives saving d − 1 < k. Update the balance normally. If still unresolved, d ≥ k + 1 certifies purchase. Drop the previous table, build and use the new one, and set balance to −b.

The same requests trigger purchases as with free exact prices. The additional cost is precisely the discarded probes. After subtracting one per request, the cost on a purchase is **k + b**. The original proof already charges k virtual direct units before paying b from the potential drop. Here each virtual unit pays a real probe. The same potential thus proves the 3 OPT bound. Processed demand sums to at most always-direct excess D and covers every purchase, proving the 2D bound as well. For a two-read index, an unresolved search may cost only k + 1 direct reads, yielding saving k − 1. That contract needs a different argument.

## Independent comparisons

Run `python3 -B independent.py` on Python 3.10+. All online methods start empty and consume the same ordered stream. The direct reference uses tuple search. The independent run policy accumulates actual savings only for consecutive misses to one version and buys on its next miss after reaching price. Hits leave it unchanged. Late accounting finishes every miss before deciding and reuses the answer on the purchase call. Quoted is the original rule with free knowledge of d, included as a diagnostic. The cap and late policies receive no prices for unfinished searches.

| Trace | Calls | Direct | Quoted | Cap | Late | Run | Offline |
|---|---:|---:|---:|---:|---:|---:|---:|
| Browse | 96 | 6,192 | 1,108 | 1,120 | 1,202 | 1,202 | 608 |
| Front positions | 96 | 240 | 240 | 240 | 240 | 240 | 240 |
| Distinct versions | 64 | 8,192 | 8,192 | 8,192 | 8,192 | 8,192 | 8,192 |
| Interrupted browsing | 96 | 5,064 | 1,145 | 1,174 | 1,230 | 5,064 | 656 |
| Large then small | 125 | 8,665 | 11,747 | 11,797 | 12,761 | 5,458 | 4,349 |
| Stop at purchase | 5 | 517 | 922 | 1,029 | 1,029 | 517 | 517 |
| Alternating runs | 392 | 25,480 | 36,480 | 38,280 | 38,280 | 25,480 | 13,192 |

Interrupted browsing interleaves 48 one-off versions with returns to the same view. The cap pays 591 completed probes, 29 discarded probes, 42 indexed reads and 512 construction and disposal operations. There are 96 owner checks, 55 price and candidate checks and one purchase. Each adaptive policy holds two IDs, a balance and one table pointer. Each nonresident decision also entails constant arithmetic, a scan limit and up to three state assignments plus table replacement on purchase. The program reports peak table slots. Common trace preparation, reply storage, diagnostic counters and interpreter operations are outside the slot totals. On this trace the additional dispatch and bookkeeping must cost less than the value of 3,890 avoided slot operations to break even. The cold trace offers no such margin. Use direct search when versions are known to be single-use.

The large-to-small trace leaves 4,096 protection units after buying for 1,024 items. All 120 later queries on 32 items miss. On the stop trace the cap attains 2D above the floor. The alternating trace reaches 37,888 / 12,800 = 2.96 times offline above the floor. No elapsed-time claim follows.

## Validation

The offline checker partitions service into direct singletons and periods retaining one key. A period serving key j pays its purchase plus all other keys' demand in the period. For each j retain the minimum earlier prefix optimum plus price minus preceding non-j demand. Adding current cumulative non-j demand prices the cheapest such period ending now. A period can end on its last use. This gives expected linear time and one record per distinct key, exclusively for validation.

The checker compares this optimum with complete decision enumeration on 1,024 short traces. It checks ordered replies, retained outputs, an empty stream, the seven fixtures and 4,096 six-request continuations. The optional `checks(Gate)` also compares reconstructed quoted costs with the original implementation. The online method draws on interruptible search, ski rental and the reviewed potential argument.
