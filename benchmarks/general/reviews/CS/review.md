# Review of filtered expansion through an output column

**Verdict — a useful niche optimization.** The verified output key gave
exact results. In its best two-column regime it eliminated a quarter of
the logical byte traffic before setup. It requires fixed byte lookups,
filtering by source code, columnar outputs and one field that determines all
the others. A short batch or independent output fields can turn preparation
into a net loss. These results establish no general elapsed-time gain.

## How much can a key save?

For k ≥ 2 columns, n input bytes, m > 0 survivors and a nonempty filter,
the direct pass costs D = k(n + m), staging the filtered codes costs
S = n + (2k + 1)m, and a verified key costs Q = n + (2k − 1)m.
All units are source plus result lengths at byte translation boundaries.
All three stop after a first empty result.

Let B = min(D, S), a comparison in hindsight. As x = m/n increases,
(B − Q)/B first increases as 2x / (1 + (2k + 1)x), then decreases as
(k − 1)(1 − x) / (k(1 + x)). The crossover x = (k − 1)/(k + 1)
gives the tight maximum **(k − 1)/k² ≤ 25%**. Setup reduces the saving.
This bound compares against the better simple path, with no claim that
a caller can choose it in advance. On a single batch the maximum absolute
saving is 2n(k − 1)/(k + 1). Even the minimum successful setup of 512k
cannot pay back against B when n ≤ 256k(k + 1)/(k − 1).

## Independent competitor and extension

`Columns(tables, drop)` starts with staging. After each nonempty input it
uses the exact survivor count to choose the next path. Direct wins ties.
It keeps one decision bit and never samples or retains input. The selector
can be wrong on every change of density.

`Columns(tables, drop, factor=True)` can derive some columns from one root
and others from a second. Map each table on all allowed codes. Take the
remaining field with the most distinct values. For every other remaining
field, construct a byte translation directly from the root image to that
field's image. Accept it only after translating the entire root image back
to the exact child image. Repeat once on unresolved fields. If any remain,
fall back to the competitor. Filter roots on original inputs only and
place every result in its original slot.

This search finds any cover by at most two roots where each child uses
one lookup on one root. A root determining the largest field must have at
least as many values. Equality makes their partitions identical, so that
field can replace the root. A removed field cannot determine a remaining
one, by transitivity. The same argument applies at the second step.
This does not cover joint decoding from pairs of values.

With r roots the translation cost is R = rn + (2k − r)m. One root is
always used immediately. Otherwise the selector chooses roots for the
next batch if (r − 1)(n − m) ≤ 2m. With two roots and k > 2, R beats
both D and S strictly for n/3 < m < n. At low density the second full
input scan can be expensive.

## Differential results

All totals below include discovery once per stream. Each stream has eight
4,200-byte batches except the single 600-byte cold batch. The same input
order was used throughout. Logical bytes include returned aliases.
The split method includes its first staged batch when it needs two roots.

| Application | Survivors per batch | k | Competitor | Reviewed plan | Split method |
|---|---:|---:|---:|---:|---:|
| Quantized scores and bands | 1,400 | 2 | 89,600 | 70,072 | 69,224 |
| Cold scores | 200 | 2 | 1,600 | 4,072 | 3,224 |
| Local weekly schedule | 2,520 | 4 | 215,040 | 218,584 | 197,000 |
| Sparse schedule | 35 | 4 | 36,120 | 39,664 | 41,600 |
| Alternating schedule | 4,200 then 35 | 4 | 235,760 | 189,604 | 207,920 |
| Three package dimensions | 4,199 | 3 | 209,972 | 271,952 | 214,188 |

* Scores attain the 25% bound before setup. In the cold case the reviewed
  one-shot entry also attempts discovery since 600 exceeds 512.
* On schedules the hour determines the six-hour band, and the weekday
  determines the weekend flag. Neither determines the other pair.
  Both direct and staged cost 26,880 per batch. Two roots cost 23,520.
  After the initial staged batch, two more such batches cover the 5,480
  setup bytes. Over eight batches the split saves 18,040 against the
  competitor. Its raw intermediate shrinks from the reviewed plan's 20,160
  bytes to 2,520. It passes 1,320 deletion argument bytes versus 704.
* Alternating dense and sparse inputs defeat the previous-batch selector.
  Independent dimensions defeat both factorizations. On that dense stream,
  simple direct translation would cost 201,576 across all eight batches.

## Costs and checks

| Setup per schema | Reviewed bytes | Split bytes | Set inputs each | Max byte comparisons, reviewed / split | Split root comparisons |
|---|---:|---:|---:|---:|---:|
| Scores | 2,872 | 2,024 | 336 | 168 / 168 | 1 |
| Schedule | 3,544 | 5,480 | 672 | 168 / 672 | 4 |
| Dimensions | 3,208 | 4,216 | 504 | 168 / 504 | 3 |

Let a count the allowed codes. With a positive and discovery enabled,
the split setup moves 256 + a + 2ka bytes plus 4a + 256 per attempted
link, at most 2k − 3 attempts. It temporarily
holds ka image bytes and O(k) metadata. Each accepted link kept in a
successful plan adds one 256-byte table and two indices. There is no
response cache. The competitor updates once per batch here, as does the
split method except on scores. Both return k immutable columns. The
instrumentation reports calls, table arguments, deletion lengths, logical
scratch and updates separately. Byte totals exclude these separate counts,
Python overhead, internal buffers and physical memory effects.

Run `python3 -B independent.py` for the standalone competitor, split plan
and scalar oracle. For the paired test, import the reviewed module and
pass it to `independent.main(module)`. The paired run compared full ordered
tuples, retained answers after later calls and plan deletion, and checked
50 edge cases. Independent enumeration of all 4,096 triples of binary
fields on four allowed codes found 400 one-root, 2,016 two-root and 1,680
three-root cases. All agreed with the cover test. The reviewed plan found
exactly the 400 single keys and produced correct results on the rest.
