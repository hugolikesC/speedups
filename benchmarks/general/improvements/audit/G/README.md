# Equal print crops at different positions

A print preview asks for the number of inked dots on each scanline of many overlapping crops. Sharing conversions by position avoids recounting a row. Sharing complete windows by their bounds also avoids copying an exact repeat. One substantial cost survives both steps. Different input rows can have the same dot count, so distinct windows can produce identical tuples.

## Sliding crops

The test constructs 383 distinct 144-bit scanlines. In each active band, nine pairs of dots each have one inked position. Moving dots between the left and right positions changes the mask while preserving the count. The 192 requests start at every offset from 0 through 191, with even offsets first and odd offsets in reverse. Each crop is 192 rows tall. All requests belong to one covered span and every pair of bounds is distinct.

With eight active bands, each scanline has 72 dots. A second strip repeats the band counts 8, 6, 7 and 5. A third starts with the uniform strip and toggles one dot on the central row. That row occurs at a different position in every crop.

| Strip | Distinct replies | Direct slots | Proposed method slots | Period demo slots |
|---|---:|---:|---:|---:|
| Constant count | 1 | 36,864 | 36,864 | 192 |
| Four repeating counts | 4 | 36,864 | 36,864 | 768 |
| One changed dot | 192 | 36,864 | 36,864 | 36,864 |

A slot is one entry in a live inner answer tuple. The check counts a tuple shared by identity once, keeping all replies alive. The figures exclude outer references, intermediate buffers, object sizes and planning. They describe the tested implementation and give no elapsed times. With w successive windows of length w, separate materialization needs w squared slots even though only 2w − 1 rows are covered.

## One possible change

The demonstration in `audit.py` handles the single covered ink span. It computes the prefix function on the converted integer counts. For a block of length u whose longest proper prefix matching a suffix has length b, let p equal u − b. The prefix match proves that entries a distance p apart agree wherever both exist. Repeating that equality proves that two in-range windows of equal length and equal start modulo p have identical contents. The block length need not be divisible by p.

Store one tuple per observed pair of phase and length. For q requests of width w, this needs at most `min(p, q) * w` inner slots plus q outer slots. Finding the period takes linear work and temporary space in u, with expected constant dictionary cost per request afterward. The single changed dot raises the period from 1 to 192. All windows then need their own tuples and the extra pass saves nothing. Sampling alone could miss that dot.

A practical integration could restrict this pass to spans whose distinct partial windows contain many more positions than the span itself. A uniformity check can handle constant blocks with no prefix table. Exact equality and interchangeable results are essential. A similar opportunity arises when different sensor readings become the same sequence of quantized display levels. Arbitrary converters with expensive comparisons or type-sensitive outputs need separate justification.

## Verification

Run `python3 -B audit.py trial.py improved.py` with the two reviewed sources. The independent reference clips endpoints explicitly, counts binary digits, expands tabs by column and decodes packet fields from bytes. The test covers every scanline sequence of length n from zero through four over four masks. Each sequence receives all pairs of endpoints drawn from the integers −n−1 through n+1 and the omitted bound `None`. Additional batches exercise singleton and empty requests, huge bounds, normalized aliases, touching and overlapping ranges, different input orders, repeat sampling boundaries and signed packet values.

Across 486 batches and 45,597 requests both implementations agreed with the reference in type, value and order. All 975 saved batch replies, including the three demonstration results, were checked again after later calls. The checks cover synthetic batches and give no distribution estimate for real print jobs.
