# Rechecking a failure that moves with an edit

Will every line of an 80-line conference program fit in 54 columns after tab expansion? An editor pastes 16 workshop listings followed by a notice that runs past the margin. Moving the block changes the line number of the notice. Its distance from the start of the block stays the same.

The editor already knows the paste position. A direct validator starts there, scans to the end and wraps to the beginning, stopping at the first failure. The predictor follows this order on the first preview and records the distance to that failure. On the next preview, it adds that distance to the new paste position, wraps if needed and tests that line first. One failure settles the question.

## When to stop guessing

If the proposed line passes, resume the direct scan from the supplied start and skip the line already checked. If an earlier line in scan order fails, direct validation would have stopped before reaching the guess. The predictor pays for one extra check and switches to direct order for the rest of the session.

If the first failure comes later or every field passes, both methods visit the same fields. If the predicted field fails, one check suffices. Over any prefix of a session, the validator therefore makes at most one extra call relative to direct scans with the same starting positions. The bound allows arbitrary correlations between checks.

While active, the predictor records each new failure distance and clears it after a successful scan. It scans directly when the offset is zero or outside the current sequence. Empty input passes. Setup stores a distance and a flag for an optional size check. No training scan or saved input is required. If the predicted field fails, one index calculation suffices and the state stays unchanged. A passing guess can require separate scans before and after the skipped position.

## What the checks cost

In `experiment.py`, both methods checked 17 lines on the first preview. The next three failed on the predicted line. Over four previews this gives 68 direct calls and 20 with prediction. The corrected fifth preview required all 80 lines, bringing the totals to 148 and 100. The work saved on 48 calls must cover setup, indexing and branching.

Across four staffing proposals, the direct scan checked 40 days and the predictor checked 17. For four graphic placements, the counts were 89 and 26 mask rows. These are observations from synthetic inputs.

The choice of start matters. When the first field always failed, checking it first took four calls across four requests. Misleading starts cost 92 calls in direct order and 93 with prediction.

Work per call can vary sharply. In a separate four-request example, both methods made five calls. The direct checks covered 80 bytes. The predictor repeatedly chose a long failing row and processed 24,608 bytes. An optional guard disables prediction when a candidate is longer than the starting field. It restored the 80-byte total and also prevented useful jumps in the conference program.

## Where it applies

Use this for a Boolean result per request, in arrival order. The input must support stable indexing. Field access and checks must finish without exceptions or side effects and give consistent results in any order. Requests for the first error or a complete list of errors need a different procedure.

The programs in `trial.py` explore a related case where each edit identifies the item it replaces. If each check depends only on its own item, an unchanged failure rules out approval. Keep the latest untested value per position and check those values when the failure clears. This can discard intermediate versions without losing any answers.

The examples check departure boards for wide rows, warehouse plans for negative stock and halftone tiles for excess ink. In the adverse case, a required catalog title is missing while each other label changes once. Every pending label still needs a check when the title returns.
