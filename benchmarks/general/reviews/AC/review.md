# When a correct rejection prediction costs more

**This is a useful niche optimization.** Grouping rows by an observed
failure transfers to production scheduling. The learned order can save
substantial work when checks cost about the same. Its hit rate alone is
a poor guide to whether it helps. Two workloads gave exactly 2,226 correct
guesses in 2,298 attempts during edits, with opposite conclusions.

## Transfer test

Each of 192 production lines has spare capacity in 48 time slots. A line
is eligible if all requirements hold. Each assignment changes one input.
The answer is a complete immutable byte vector in line order. Predicates
must be pure, total and independent of evaluation order. Every source read
must be declared. A first-error report would require different semantics.

* **Overlap** raises two adjacent demands, then releases them in the same
  order. A failure can hide a change to a second slot. Twelve pairs give
  48 edits, each affecting one rule.
* **Late** varies uniform demand between 8 and 9. All 48 checks depend on
  it. Only the last slot can reject. Twelve lines alternate eligibility.
* **Guard** starts at demand 2, then alternates 10 and 8. Two predicates
  read this input. One checks the peak rating. The other scans a shift
  until a slot fails. On 180 lines the last slot always fails and the
  cheap rating check rejects on every edit. The other 12 lines alternate
  eligibility. Both Late and Guard change the output on all 12 edits.

The table gives initial work + edit work. A cell is one capacity or rating
comparison. In the first two columns each callback checks exactly one cell.
Fixed and Learn use the reviewed implementation. Direct scans in declared
order. The other three methods are independent implementations.

| Method | Overlap cells | Late cells | Guard cells | Guard callback calls |
|---|---:|---:|---:|---:|
| Direct | 9,216 + 312,372 | 9,216 + 110,592 | 9,408 + 5,760 | 384 + 2,376 |
| Fixed | 9,216 + 130,892 | 9,216 + 110,592 | 9,408 + 5,760 | 384 + 2,376 |
| Learn | 9,216 + 105,816 | 803 + 5,970 | 9,229 + 107,280 | 205 + 2,376 |
| Masks | 9,216 + 9,216 | 9,216 + 110,592 | 9,408 + 5,760 | 384 + 2,376 |
| Since | 9,216 + 10,308 | 9,216 + 110,592 | 9,408 + 5,760 | 384 + 2,376 |
| Guarded | 9,216 + 10,308 | 9,216 + 11,232 | 9,408 + 5,760 | 384 + 2,376 |

Learn's correct predictions bypass the cheap guard. Its two-miss cutoff
never sees a problem. The extra edit work is exactly 180 × 12 × 47 =
101,520 comparisons. With longer shifts that penalty grows even at the
same prediction accuracy. Fixed protects a deliberate cheap-first order.

## Competitor and improvement

**Masks** stores the known successes of each row as an integer bit mask,
plus one failure bit. Each relevant edit clears affected bits on every row.
An untouched failure still suffices. Otherwise only unknown checks run,
in declaration order. This keeps partial successes even for rows that
have never passed. With R rows, K sources and M checks, the row masks and
per-source invalidation masks can take O((R + K) M) bits plus object
overhead. Wide integer operations scale with mask width.

**Since** keeps the failure groups but replaces a single-key proof with
the revision of each row's last complete pass. Move affected rules to the
front of one global list ordered by last edit, retaining declaration order
within ties. On revisiting a row, stop at the first rule no newer than its
last pass. Everything after that point still passes because no declared
dependency changed. A row without a pass starts at −1, earlier than every
rule. Update the row revision only after proving success. Skipped rows
retain a valid failure. This covers hidden changes across switches of key
without a history of edits or a per-row rule table.

**Guarded** additionally tries a displaced old failure in second position,
after the first affected check passes. Skip its later duplicate. This is
safe because the invalidated failure was touched in the present edit. It
recovers much of the Late saving while preserving the leading guard.
It cannot protect an expensive guess from a cheaper rejection further down.

## What the counts cost

All incremental methods index 48, 48 and 2 dependency edges respectively.
The group methods allocate M+1 buckets, store R row IDs and one proof slot
per row. Since and Guarded add M ordered rule entries. Revision integers
grow logarithmically with the edit count. Initial grouping writes 192 IDs.
Each method produces 192 bytes initially and after every edit here. The
harness retains all snapshots for verification.

On Overlap, Learn and Since both inspect 96 bucket slots, detach 72 groups
and reinsert 7,122 of 9,216 possible row visits. Both flip 4,188 flags and
freeze 9,216 edit bytes. Learn makes 6,031 guesses, skips 2,881 duplicates
and writes 2,094 stamps. Since makes 48 rule promotions, 14,244 revision
comparisons and 3,936 stamp writes, plus 9,216 revision comparisons at
setup. Its 95,508 saved edit calls must cover the net extra bookkeeping.
Masks scans and clears 9,216 row masks, skips 2,094 surviving failures
and adds 6,030 success bits. It saves 1,092 calls over Since at the cost
of wider state and visiting every row. On Late, moving all 48 entries per
edit costs 576 promotions and Since saves no calls. Guarded pays the same
promotions, 9,072 revision comparisons and 2,232 guesses during those edits,
including 2,160 successful rejections. No timing is inferred.

Run `python3 -B independent.py` for the standalone methods. Append the
directory of the reviewed `experiment.py` as an argument to include Fixed
and Learn. The program reports setup and edit work separately. It checks
every complete reply against Direct after releasing each engine, including
all 1,296 four-edit paths over three binary sources for a fixed five-rule
system, unused sources and empty cases. The evidence is synthetic. The
methods draw on short-circuit evaluation, bit sets, version checks and
move-to-front ordering. No novelty claim.
