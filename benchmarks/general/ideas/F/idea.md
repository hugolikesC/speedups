# Build an index only where two searches overlap

A short script can start with a direct search and build an index **during the second visit to each position**. It needs two integers to track demand, however long the input. With four distinct requests for JSON rules, this changed 1,952 parses to 1,008 and added 496 dictionary insert attempts and two lookups. With two distinct misses it added work and saved no parses.

## Interface

```python
from operator import ge
from experiment import AtLeast, Prefix

# Find the earliest slot that has at least the requested capacity.
slots = (3, 1, 8, 7, 12)
find = Prefix(slots, int, ge, AtLeast)
assert [find(q) for q in (10, 8, 2, 13)] == [4, 2, 0, None]
```

Use a stable random-access sequence. Each call must return the smallest original position satisfying `matches(project(row), query)`, or `None`. This preserves first-match precedence and lets the caller return the original object. Submit one query at a time, in any order. Use a fresh instance after a change to the sequence, keys or matching rules.

The projection and predicate must be pure, total and stable. A projected value must remain usable after indexing, which rules out one-shot iterators. The index must support `add(projected, position)` in increasing position order and `get(query)` giving the exact first match among those positions. Calls are sequential and non-reentrant. The three supplied implementations have different requirements.

- `ByKey` keeps the first position for each JSON setting name.
- `AtLeast` keeps only strictly increasing capacity records and their positions. The first record reaching a threshold must be the earliest qualifying slot. Lookup uses binary search.
- `ByTerm` keeps the first paragraph containing each whole word after case folding and splitting on whitespace. Queries are single normalized words.

Hash indexes require hashable keys and queries. Equality must be an equivalence relation across both, with equal values hashing alike. For example, “within one” can collapse keys 0 and 1 but lose the match at 1 for query 2. Thresholds require a total order. NaNs violate these assumptions.

## Online rule and exact cost

Construction reads the length once and keeps a fixed number of references and counters. There is no table allocation or input traversal on startup. Let a query's depth be the number of rows a direct search would inspect, including the matching row or every row on a miss.

The largest depth so far is `seen`. The second largest, counting ties, is `built`. Both start at zero. The index covers exactly `[0, built)`. On a hit it already knows the first answer. On a miss the search can skip that prefix. It adds rows from `[built, seen)` as it reaches them, even the winning row. Rows beyond `seen` get the direct test alone. Every scan stops on its first match.

For a new depth d, the extra visits are max(0, d − built). The new indexed length is max(built, min(d, seen)). These are exactly the increase in the sum of the top two depths and the updated second depth, respectively. Equivalently, every position visited by one direct search gets examined once. Every position visited by two or more gets examined twice and indexed once.

For any stopping point let D be the sum of depths and W and S the largest two, padded with zeros. Direct search makes D projections. Indexing on first visit makes W projections and W additions. The second-visit rule makes **W + S projections and S additions**, never more projections than direct. On a nonempty sequence it creates one index if the second call arrives, then performs exactly one index lookup per subsequent call. Its first possible saving in projections occurs on call three.

There is an optional permanent veto. If `admit(key)` fails during promotion, discard the table, test this row, and finish the query directly from there. The earlier prefix has already failed. Subsequent calls scan directly. If the veto occurs at zero-based position i, it costs i additions and i + 1 guard calls in total, plus disposal. The visit formula holds through that query, then add the later direct depths.

## Reproduce the comparison

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10 or newer. The demonstration compares the full ordered answer lists on identical synthetic data. All counts below are operations, with no elapsed-time inference.

| Scenario | Calls | Direct visits | Eager setup visits | First-visit visits | Second-visit visits | Added rows | Updates | Gets | Held entries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| JSON rules | 4 | 1,952 | 512 | 512 | 1,008 | 496 | 496 | 2 | 496 |
| One deep JSON lookup | 4 | 583 | 512 | 512 | 541 | 29 | 29 | 2 | 29 |
| Two JSON misses | 2 | 1,024 | 512 | 512 | 1,024 | 512 | 512 | 0 | 512 |
| Capacity slots | 4 | 1,955 | 512 | 512 | 1,009 | 497 | 496 | 2 | 32 |
| Manual paragraphs | 4 | 1,952 | 512 | 512 | 1,008 | 496 | 1,984 | 2 | 560 |
| Wide paragraphs | 4 | 127 | 32 | 32 | 64 | 32 | 2,048 | 2 | 2,048 |
| Wide with veto | 4 | 127 | 32 | 32 | 127 | 0 | 0 | 0 | 0 |

The last four columns refer to the second-visit rule. Visits count projection calls. Only eager indexing visits rows at setup and skips the per-row predicate. Updates count dictionary `setdefault` calls, including duplicates, or record-high comparisons. The two capacity lookups take at most 11 binary-search comparisons in total. The script also reports input bytes or text characters supplied to projections, tokens produced, index creations, guards, predicate calls and peak entries. A word test can inspect multiple tokens. Hash operations count API calls. Actual costs include key sizes, collisions, allocation, table growth and disposal.

On the first JSON stream the cumulative direct counts are 512, 992, 1,488 and 1,952. The online counts are 512, 992, 1,008 and 1,008. The four calls feed 29,012 bytes to the parser versus 56,168 directly. The first-visit control does better on these deep requests. On the skewed stream, indexing on first visit keeps 512 entries versus 29 with the second-visit rule.

## Break-even and limits

Suppose a projected row and test cost r, an index addition costs b, and A covers all remaining selector, lookup, guard and storage costs above direct execution. Savings require

```
r (D − W − S) > b S + A
```

For the skewed stream the condition is 42r > 29b + A. Against first-visit indexing the same stream saves 483 additions at the cost of 29 extra visits, plus the difference in overhead. The eager control also saves predicate calls. Use the separate counts when row costs vary.

A limited worst-case guarantee follows in this row model. Give an ideal chooser two independent options for each row demanded f times. It may pay r on every demand, or pay r on the first demand and b to cover that row forever. Its minimum for f positive is min(fr, r + b). For f = 1 the online rule pays r. For f at least two it pays 2r + b. When b = r this is at most 1.5 times the ideal row cost, plus the separate overhead A. This comparison excludes shared coverage across rows, result memoization and strategies that avoid the first test.

A wide paragraph emits 64 tokens. An illustrative eight-token cap declines on the first guard call and avoids all 2,048 insert attempts, giving up 63 saved projections. The veto may also reject later useful work. Retained space scales with distinct indexed keys and their content, or two arrays of record highs and positions. A changing source can erase the benefit entirely. Four identical absent queries need only 512 parses with a one-entry result cache around either search. The unwrapped rule needs 1,024. The checks include that stronger control.

The reasoning draws on established rent-or-buy analysis, second-reference cache admission, adaptive database indexing, inverted indexes and prefix maxima. The useful simplification here comes from the nesting of the prefixes that ordered searches inspect.
