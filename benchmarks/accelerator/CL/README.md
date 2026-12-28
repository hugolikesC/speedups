# Previewing clothing offers across catalogue shelves

A merchandising editor previews the eight tiles to feature on a clothing page. A tile represents one style in one colour. The same swatch can appear on several shelves, and the editor needs its exact position to move or highlight it. Each refresh supplies the complete sequence of tile IDs along with absolute replacements for catalogue fields. All replacements take effect before ranking, including on the first refresh.

## Ranking rule

An ID from 0 through 95 encodes eight times the style number plus the colour number. The 123 integer fields describe the following data.

- Each of 96 `stock_i` masks and the shared `sizes` mask use six bits for available and selected sizes. A swatch qualifies when the masks have a set bit in common. Selecting no sizes excludes every swatch.
- Each of 12 styles has a `price_s` of 1 through 100000 cents and a `rate_s` of 0 through 10000 basis points. The eight bits of `retiring` identify colours that use the shared `clearance` rate, also in basis points, in place of the style rate.

An unavailable swatch scores −1. Otherwise the raw score is the saving in cents, rounded to the nearest cent with half cents rounded up. The display uses tier zero for unavailable tiles, tier one for available tiles saving less than $5 and one additional tier per full $5 saved, capped at tier 21 for $100 or more. A saving of 499.5 cents therefore reaches tier two.

Return eight zero-based positions in descending tier order with earlier positions first among ties. Unavailable tiles fill any shortfall in position order. Repeated IDs occupy distinct positions.

## Two editing sessions

The ordinary case has 36 previews of six shelves with 24 tiles each. A stock correction, small shelf edit, style promotion, partial stock sync, swap or size selection changes at most four tile IDs per transition. A field edit can still affect many displayed tiers.

The adverse case previews 32 regional plans. Five shelves keep their 120 placements. A local shelf has 12 to 28 tiles. Each region supplies its own stock, size selection and promotions. A stable layout can hide extensive changes in who qualifies.

## Specialist

Each call builds its own field map and tables. For each style there are just two possible tiers before the size check, one at each applicable rate. Rounding and binning can share a division because flooring a nonnegative quotient and then dividing it by 500 with floor gives the same integer as flooring the original quotient divided by 500. The specialist adds 5000 to the price times the rate and divides by 5000000 with floor before applying the cap and base tier.

A changed price or style rate refreshes its eight colours. A change to clearance or retiring colours refreshes every style. A stock edit affects one eligibility check, while a size selection refreshes all eligibility checks. The first frame and batches of at least 24 replacements rebuild both tables. This threshold is a heuristic. A byte translation then maps the entire current sequence of IDs to tiers, preserving positions and duplicates.

The reusable shortcut uses the previous eighth-place tier as a cutoff. Replace every tier strictly below that cutoff with zero in both ordered tier sequences. Equal resulting sequences guarantee the same answer. At least eight positions were at or above the cutoff and every such position retains its exact tier. No lower position can enter that group. When the cutoff is zero the comparison is exact. Keeping ties matters because an earlier tile newly reaching the cutoff can displace the last winner even if every old winner keeps its tier.

On the first frame or a failed comparison, the specialist searches the tier bytes from tier 21 down to zero. Within each tier it takes successive matches from left to right until eight positions have been found. It saves the current sequence masked at the new cutoff for the next comparison.

## Transfer and limits

A runtime with exact postprocessed scores can apply the same test without knowing the catalogue fields. With a complete list of changed positions and unchanged length, it need only check that every changed score stayed strictly below the old cutoff. It must include positions affected by both item edits and field updates. A score that stays equal needs no check against the cutoff. For general signed scores, use a distinct marker for lower values. The proof requires a fixed number of winners, position-based ties and an answer consisting solely of positions.

Here each frame still takes linear work to form and compare the tier sequences. A failed comparison can add up to 22 scans and a new mask pass. The test can decline reuse on length changes or changes to losing ties even when the answer is unchanged. The dense tables rely on small ID and tier ranges. Auxiliary storage beyond the input and answers is bounded by the catalogue tables and a few frame-sized byte strings.

## Checks

Run `python3 -B check.py` from this directory. The check evaluates every placement from fresh field values, verifies the monetary rule by quotient and remainder, and sorts all positions. It compares complete ordered answers and exact types, reverses replacement order, and exercises hand-checked winners, duplicate placements, cutoff ties, rounding boundaries and mixed replacement batches.

Across the two visible seeds the cutoff test certified 55 of 70 ordinary transitions. Only 21 had identical tier sequences. It certified none of 62 regional transitions, all of which changed the answer. These are observations about the generated previews. They count opportunities to skip ranking and do not measure execution time.
