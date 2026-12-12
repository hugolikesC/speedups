# Protect requests in the next window

**Strict admission.** `run(evaluate, batches, max_entries)` starts cold. Every miss frees a slot if necessary, evaluates the requested ID and admits its result immediately. Each batch produces a fresh list in request order. The cache holds at most K results throughout service, including while a new result is being computed. The evaluator must be pure and stable within a run.

## One example

With two slots, suppose the residents are `a, b` from oldest to newest. The next batch is `[c, a]`. Ordinary LRU evicts `a` for `c`, then computes `a` again. Looking ahead lets us evict `b` instead. Both policies finish with `c, a` in that order.

## The rule

Split a batch into successive windows of K requests, allowing a shorter last window. A batch that fits in K requests or already consists entirely of hits can use a single window. Either way, the window names at most K distinct IDs.

The result dictionary stores actual residents. A second dictionary stores IDs with `None` as the only metadata value. At a boundary its keys are in most-recent-first order. For a new window, insert its IDs in reverse request order, keeping the first insertion of each ID. This orders them by last use. Update that dictionary with the old order. Existing keys stay in place, so the remaining old IDs follow in their original relative order. During service a full-cache miss removes the last ID in this plan.

## Why no extra misses are possible

Let C be the starting residents and D the window's distinct IDs. At a full-cache miss some ID in D is absent. Since D has at most K members, at least one resident lies outside D. Such residents are untouched members of C at the tail of the plan. Removing the oldest of them preserves every resident in D. Thus each ID in D outside C incurs exactly one miss, at its first request. Every policy starting with C must incur those misses. No step reads back an earlier output.

After the window the plan contains D in last-use order, then as many untouched recent residents as fit. This is exactly LRU's state because no more than K distinct IDs appeared. Induction from an empty cache proves the same boundary state after every batch. Every miss here is also a miss at the same position under LRU.

For an ID x in both C and D, take the union of the IDs initially more recent than x and the IDs preceding its first request in this window. Exactly one evaluation is saved for x if this union has at least K members. That is precisely when LRU has evicted x before first use. After a request, at most K−1 other distinct IDs can precede a repeat in the window.

After warming K slots with IDs 1 through K, request one new ID followed by 1 through K−1. LRU misses K times in that batch. This method misses once.

## Limits

When all requests hit or every ID is new, the evaluation counts tie. This method still builds an order and may scan a long batch for membership. Even a one-request batch can copy K metadata entries. A native LRU can be cheaper. Only evaluation counts are guaranteed.

The window cutoff can miss a better schedule. With two empty slots and `[a, b, c, d, a]`, both this method and LRU miss five times. Keeping `a` and evicting `b` for `c`, then `c` for `d`, costs four misses and still finishes with `d, a`.

For n requests, expected dictionary work is O(n + K) assuming constant-cost hashing and equality. Scratch uses O(K) references beyond the output. A plan can contain up to 2K IDs while the old order and a window of at most K copied references are still live. The long all-hit path scans the supplied list directly. Only the resident mapping and its order survive between batches.

## Check

Run from this directory with Python 3.10 or later.

```sh
python3 -B check.py
```

The test compares a list-based LRU at each request and boundary, checks capacity and admission, and exercises a one-pass source that rewrites its list after every yield. It also verifies exact miss counts against `functools.lru_cache` for rotating, all-hit and all-new batches.
