# League fixture form comparison

A fixture page shows a comparison bar for each upcoming game. The bar summarises how well the home and away sides played in their last five completed league games. A feed can remove finished fixtures, promote a division to the top of the page and bring more fixtures into view. Each refresh supplies the whole page in display order. The answer contains one integer per card in that order, including duplicates. There are no adjustable fields.

## From results to a bar

A team history is a five-digit base-three number, oldest result first, with leading zeroes kept. The digits 0, 1 and 2 mean loss, draw and win. Each item packs two history codes as 256 times the home code plus the away code. Both codes must be in 0 through 242. The item contains raw results and requires no team lookup.

Award 0, 1 or 3 points for a loss, draw or win. Multiply each game's points by its place in chronological order, from 1 for the oldest to 5 for the newest. Subtract the away total from the home total. Divide this signed margin by 9, round to the nearest integer and add 5. An integer margin cannot give a half step. The bar runs from 0 for the greatest away advantage through 5 for balance to 10 for the greatest home advantage.

For example, five home draws earn 15 weighted points. An away side with four losses followed by a win also earns 15, so the bar sits at 5. If that away win came first, it would earn only 3 points and the 12-point home advantage would move the bar to 6.

## Two ways to browse

The generator simulates 12 divisions of 16 teams with rotating round-robin pairings. Each division starts with five completed rounds. Clubs differ in strength and each simulated match supplies complementary results to both sides.

* The ordinary page covers the next two match dates per division. Early and late results arrive in batches of four games from one division. A completed date drops out, exposing the next date. A reporting division occasionally moves to the front. The initial page and 24 updates contain 4,224 cards altogether.
* The adverse session visits 25 archive pages from independent groups of divisions. All 4,800 cards follow the same rules. Whole pairs rarely recur even though the individual histories still come from the same small domain.

On seeds 1 and 2 the ordinary streams contained 406 and 407 distinct packed pairs. The archive streams contained 4,528 and 4,533. These are observations from the generated examples. The algorithm works for any valid sequence of pages.

## Specialist and correctness

Each call constructs a lookup in three steps.

1. Start with one empty history worth zero. At weight w, expand every prefix in digit order by adding 0, w and 3w. The three children of prefix p have codes 3p, 3p+1 and 3p+2. Induction over five rounds gives all 243 weighted totals in history code order after 363 additions.
2. Every team total lies between 0 and 45 inclusive. Make a byte scale whose entry j is the bar for margin 45 minus j, for j from 0 through 90. For a home total h, start a byte translation table at offset 45 minus h in this scale. Translating an away total a selects entry 45 minus h plus a, exactly the bar for h minus a. Padding supplies full 256-byte translation tables and a 256-byte away row. Valid histories never select the padding.
3. Translate the away row once for each of the 46 home total indices. Concatenate the appropriate rows in home history code order. The packed item is now its own byte offset. Map that lookup over each page as it arrives, preserving order and multiplicity.

Setup includes 91 bar evaluations, 46 translations of 256 bytes each and a 62,208-byte final table, plus temporary storage. Every card still requires a lookup and an output slot. Nothing is retained across calls. A short session may recover little of the setup cost. Increasing the history length by one game triples each history domain and multiplies the number of valid pairs by nine.

## Transfer to a general runtime

A runtime with a declared finite input layout and a pure computation graph can recognise the same function applied separately to two components. Tabulate that function once. Group components by equal intermediate values, then compute the remaining pure stages on those smaller ranges. Here the subtraction also permits a single shared scale. A compact output type and a small product of input domains make direct addressing practical. Materialising rows trades extra memory for a single lookup per item.

Use bounds on the component domains, the result representation and a job's memory budget before choosing a table. When the product is large, caching individual components on demand can preserve reuse across new pairs. A runtime that only sees an opaque function needs an explicit decomposition or a fallback to evaluating whole items. Changes in any shared inputs to a cached stage would require invalidation.

## Checks

Run `python3 -B check.py` from this directory. The checks compare complete replies with fresh evaluation, validate the input and output contracts on both visible seeds, exercise a hand-calculated page and independently enumerate all 59,049 legal history pairs. The diagnostic overlap counts match equal items between neighbouring pages up to their multiplicities. The position counts require equal items at the same index.
