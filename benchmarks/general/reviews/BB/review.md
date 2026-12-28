# When two prefixes beat one certified view

**Verdict — niche optimization.** The original run certificates avoid individual tag checks, but keep only one value per slot. They lose substantial reuse when two short views of the same slots recur. A competing cache with the same result budget made 1,035 builds versus 7,111 for Runs on 19,102 requested rows. Even the improved admission rule below loses to that competitor on the combined traces.

## Transfer test

A sensor archive interleaves six channels, each with 96 time buckets. Each bucket has 16 fixed integer samples. A request supplies six thresholds and a length n from 0 to 576. The reply is the first n buckets in chronological, then channel order. Each record is an immutable tuple of slot ID, threshold and count of samples at or above that threshold. One build makes 16 sample comparisons. The threshold fully determines the varying part of a slot's answer.

Every algorithm reads a threshold once per active channel. Regular interleaving gives the channel prefix length arithmetically. All caches have a limit of 96 resident results per channel. Output tuples belong to the caller. Capacities count results, with metadata and temporary references charged separately.

- **Direct** builds every record. **Runs** reimplements the original position-ordered cache with a stack of equal-key runs per channel. **Guarded** preserves a sole conflicting run by serving that channel directly for one request, then admitting the next touch.
- **Recent**, the competitor, holds up to two threshold-specific vectors per channel in recency order. Extend the requested vector only as needed. Trim just enough of the other vector's tail to fit, evicting the older key on a third threshold. Each vector certifies a whole prefix. Strided slice assignment restores global order.
- **Reserve**, the improvement, protects the preceding threshold's most recently requested resident prefix when switching keys. If p values are protected and capacity is m, retain at most m − p requested values and build the excess directly into the reply. A repeated key can reclaim the space. No predictions or future requests are used.

All retained vector entries have the indicated threshold and rank. Dropping a suffix preserves that property. Extensions and bypasses compute the precise requested records. Thus neither overwriting a short prefix nor revisiting an older key can relabel stale data.

## Falsification results

Run `python3 -B independent.py` with Python 3.10+. Seeds 31 and 89 give 48 requests per family each, with sample seeds 1031 and 1089. Counts include cold starts. Each entry is a record build count.

| Family | Direct / requested | Runs | Guarded | Recent | Reserve |
|---|---:|---:|---:|---:|---:|
| Short | 19,102 | 7,111 | 8,437 | 1,035 | 1,035 |
| Mixed | 30,951 | 11,591 | 12,659 | 6,183 | 6,283 |
| Alternating | 40,296 | 37,283 | 20,884 | 25,921 | 13,800 |
| New threshold twice | 40,512 | 20,256 | 39,668 | 20,256 | 32,584 |
| Always fresh | 40,080 | 40,080 | 40,080 | 40,080 | 40,080 |
| Total | 170,941 | 116,321 | 121,728 | 93,475 | 93,782 |

Short and Mixed switch one to three channels at a time, asking for roughly 25–46% and 30–81% of the archive. Short fits both versions. Alternating switches all channels between two fixed wide views. In the twice-used family, Reserve bypasses the very tail needed next, costing 12,328 extra builds over Recent. With no repeated keys, Direct avoids all cache overhead. Use Direct for known single-pass scans and Recent when alternation lacks supporting evidence.

## A narrow optimality result

For one channel, alternate different keys at fixed lengths a and b, each at most m. Assume an opaque builder and storage only of complete results. The first pair needs a + b distinct builds. At the start of every later pair at most m of those results can be resident, so at least max(0, a + b − m) builds are necessary. Reserve retains the first a and up to m − a of the second prefix. Each subsequent pair rebuilds exactly the unavoidable excess. Offline enumeration checks all 14 positive width pairs for capacities 1 through 3 over three cycles, allowing arbitrary retained subsets.

This bound excludes compressed representations, access to past replies and alternative ways of computing counts. For these particular samples a sorted index or a histogram could change the underlying calculation. No universal runtime inference follows.

## Discovery, setup and maintenance

The ten traces give 2,880 active channel visits per method. Each fresh run cache initializes 576 value cells, six stacks and six flags. Each vector cache starts with six empty banks and six length cells. Direct has no persistent cache. The packed layout avoids building an owner index. The table counts tag equality tests, descriptor pushes plus pops, value stores, value evictions before teardown, uncached bypass builds, and extra references copied into short vector slices.

| Cache | Tests | Edits | Stores | Evictions | Bypass | Slice refs |
|---|---:|---:|---:|---:|---:|---:|
| Runs | 3,467 | 3,250 | 116,321 | 112,291 | 0 | 0 |
| Guarded | 3,098 | 1,888 | 55,945 | 51,979 | 65,783 | 0 |
| Recent | 4,550 | 3,580 | 93,475 | 87,832 | 0 | 27,255 |
| Reserve | 4,550 | 3,580 | 54,226 | 48,583 | 39,556 | 26,630 |

Recent trimmed 1,685 tails and Reserve 497. Reserve writes one previous length per active channel. Guarded writes one flag per visit and queued 1,003 bypass groups. Every method materializes 170,941 list entries and as many tuple entries. Direct and the vector methods also initialize those list slots. Guarded overwrites its bypass positions after copying the resident prefix. Builds saved must cover this work and cache maintenance. No clocks were used.

The script compares complete ordered replies after engine deletion, checks resident accounting and repeats with every cutoff on smaller archives, including empty requests. The design uses familiar prefix memoization, recency and cache admission. No novelty claim.
