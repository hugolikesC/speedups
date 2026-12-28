# Reusing ordered scan results after an insertion or deletion

A sensor monitor flags any jump greater than 15 between successive readings. A page starts with 12 and ends with 27. If the preceding page ended with 10, the first reading raises no flag. Insert a page ending with 44 and the same reading now raises a flag. The monitor must reconsider the page even though its contents are unchanged. By the end of the page, the previous reading is 27 in both scans. From there the monitor can reuse the results of the unchanged suffix.

## Finding the old page

The scanner processes a sequence of immutable pages from left to right. A pure function takes a page, an incoming state and a setting. It produces an immutable output row and the next state. The scanner returns all rows in order and the final state. It keeps the last input and reply along with the state at every page boundary.

An insertion or deletion leaves the prefix at the same positions and the suffix at the same distances from the end. For each new page, try those two positions in the previous input, starting with the alignment that last worked. Accept a candidate only if it is the same page object and its incoming state equals the current state. On a hit, copy the row reference and take the saved outgoing state. Otherwise run the function.

This rule preserves order even if a page occurs several times. Each decision starts from the exact state produced by all preceding pages. A match therefore gives the same row and state as a fresh evaluation. Moving several sections at once can make valid matches harder to find.

The implementation uses bounded integers for state and setting. A change of function identity or setting forces a full scan. Changes to hidden mutable settings would escape this check. Position must be explicit in the state or page if it affects the output. Given the same tuple object, starting state and rules, the scanner returns the entire saved reply.

## Work observed

In `experiment.py`, each application starts with 32 pages of 128 bytes. Successive jobs prepend a page, insert two copies of a page, delete four pages, swap two, replace one and repeat the last input. The checks compare every row and the final state with a direct scan, including after the scanner is discarded.

The direct scan evaluated 224 pages across seven jobs per application. Reuse evaluated 42 for quoted text classification, 44 for detecting sensor jumps and 47 for a basket discount that makes every fifth item free. Those totals include 32 evaluations on first use, when reuse also stored 33 boundary states. Excluding the final repeat leaves the same reuse counts against 193 direct evaluations.

The sensor scan with reuse made 169 candidate probes, 155 state comparisons and six endpoint checks. It wrote 199 state slots. Assembling the output still required 193 row references across the six distinct scans. Both snapshots can be live during an update, and releasing the old references can take linear work. Each new scan needs linear bookkeeping plus the cost of misses. The savings in page evaluations depend on the edit sequence.

## Limits and further tests

If neither endpoint matches, the scanner skips the search and may miss a shared middle. Rebuilding pages as equal but distinct objects also defeats identity matching. In a three-job test, changing one quote flipped the state throughout the suffix. Both methods evaluated all 96 pages and reuse added 64 probes. A direct scan is a reasonable choice for cheap pages or a single job.

A related approach in `trial.py` looks inside a page for a token whose output and outgoing state are independent of the incoming state. With a different entry state, only the prefix before that token needs replay. The programs lay out catalog words across hard line breaks, update warehouse stock across bin changes and dither grayscale strips with black margins that clear the carried error. The adverse case supplies fresh, short image tiles with no black pixels.
