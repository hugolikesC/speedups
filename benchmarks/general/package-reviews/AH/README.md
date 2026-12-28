# Guarded matches with overlapping openers and shared markers

Run `python3 -B audit.py "$REPOSITORY_ROOT"` from the audit directory, supplying the checkout root as the sole argument. The audit loads only `speedups/guarded.py` from that checkout. It uses the standard library and synthetic text and byte strings.

## Correctness

The public compiler and an experimental shorter lookbehind agreed with the guard-first reference in 9,517 search windows. The comparison covers `finditer`, `findall`, `match`, `search` and `fullmatch`. Match records include every span, the full result, numbered and named captures, last participating group and the search bounds. Additional checks cover splitting, replacement, capture metadata and seven invalid calls. The pattern source itself differs by design.

For every word of length two through six over the letter a and a line feed, the audit tries every proper self-overlap. The first occurrence starts immediately after an excluded character just outside the search window. An empty suffix checks that the rejected occurrence cannot consume the next start. A captured digit and a shortened window check suffix placement. Other inputs cover equal marker and guard values, combining characters, non-ASCII bytes, embedded zeros, escaped syntax, scoped flags and conditional captures.

## Sharing one exclusion test across rules

A table renderer can have several annotation rules with the same opener but different field parsers. Group rules by equal literal marker within one text type. Start with every distinct guard as a possible reason to skip its rules. For each marker position, remove any guard that does not immediately precede that position. A surviving guard rules out every match after a complete scan. With no marker, all rules can be skipped.

Advance by one unit after finding a marker. In `copy![[[tag06a]]`, the first double bracket follows both `!` and `copy!`. The second starts one unit later and follows neither. Skipping the width of the first marker would silently discard two matches in the test. The guard check also needs access to text before the requested start.

The diagnostic retains the original compiled search for every rule it cannot exclude. This preserves the original window and independent nonoverlapping matches for each alias. Calling an anchored match at each candidate would change the observable match position attribute `pos`. Sharing this pass requires an eager batch of rules over the same immutable input and window.

The audit uses 16 rules from two guards and eight suffixes. The mixed batch contains 38 distinct documents. Twenty-four have no opener. Both guards block every opener in six documents and only one guard does so in another four. Two documents have overlapping starts and two have immediately allowed openers. Counts below are the same separately for text and bytes.

| Input | Baseline regex calls | Retained regex calls | Literal finds | Guard checks | Matches |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mixed batch | 608 | 96 | 120 | 144 | 44 |
| Late allowed opener | 16 | 16 | 129 | 258 | 2 |
| Same late opener with budget | 16 | 16 | 16 | 32 | 2 |

The late case has 128 excluded openers followed by one allowed opener. The extra scan saves no regex calls. A budget of one literal find per rule per document caps speculative work. On budget exhaustion, discard all provisional exclusions. This kept the mixed counts unchanged. The counts exclude the independent verification passes. They do not make a regex call, a literal find and a guard check equivalent units of work.

## Removing a duplicate literal from one search

The public expression consumes the marker and then looks behind for the guard followed by that same marker. At this point the final marker is already known. The audit replaces its second occurrence with `(?s:.{m})`, substituting the literal length for m. This consumes exactly m units inside the assertion, including newlines. It introduces no capture and leaves the flags of the suffix alone. Ordinary dot without the scoped flag gives a wrong first match for marker `x\nx`, guard `!` and text `!x\nx\nx` when each escape represents a line feed.

For 4,096 copies of a, a marker of 128 copies and a guard of one copy, the first match succeeds. All 3,841 remaining starts with room for the marker are blocked. At those starts the public lookbehind describes 495,489 literal positions. The alternative describes 3,841 literal positions and 3,841 fixed-width wildcard runs. The audit also checks each blocked start directly. These are expression-level counts. The engine may implement fixed repeats differently across versions, and a short marker or rare rejection leaves little redundant work to remove. No runtime comparison was made.
