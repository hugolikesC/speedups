# Brush impact overlay on masked canvas layers

A drawing tool previews where a stroke would add or remove visible opacity. A neutral swatch means little or no change. Positive and negative palette offsets distinguish paint from erasure. The overlay previews the active layer before compositing it with other layers. It never commits a stroke.

Each frame contains a row-major grid of samples. Each sample packs four unsigned bytes, from least significant to most significant, followed by a tool bit.

| Bits | Meaning |
| --- | --- |
| 0–7 | Existing layer alpha A |
| 8–15 | Layer mask M |
| 16–23 | Layer opacity L |
| 24–31 | Brush tip coverage T, including pressure |
| 32 | Paint when zero, erase when one |

The target alpha is 255 for paint and 0 for erase. The tip moves the existing alpha a fraction T/255 toward the target. The mask and opacity each scale the visible change by another fraction. With P equal to (target − A) × T × M × L and D equal to 255³, the score is P/D rounded to the nearest integer. The palette rounds that score divided by 17 to an offset from −15 through 15. Each input position receives its own answer, including repeated samples.

## Editing sessions

The ordinary session shows a 16 by 12 preview of a flat cutout. The artist pauses, nudges the brush, pauses again and briefly switches to an eraser on a textured detail layer. The next preview restores the cutout. Four such interruptions separate the quiet intervals. The adverse session pans a wide soft tool across four grainy washes while pressure and alignment vary. The mask fades across the sampled area. Adjacent views overlap spatially but their packed samples usually change.

## Reusing a settled view

The specialist keeps the previous input and also remembers the most recent input seen twice in a row, along with its answer. A one-off preview replaces only the previous input. After several unrelated previews, an exact return to the settled view can still reuse its entire result. Comparisons use the full tuple, including length, order and repetitions.

In the two ordinary sessions there were respectively 12 and 10 immediate repeats. Both had four additional returns to the settled view. Each return skipped 192 per-sample requests, 768 per session beyond immediate repeats. Neither adverse session had either kind of repeat. Tuple comparisons still cost work and a different view held twice replaces the saved one.

A general runtime can use the same rule for any pure sequence transformation. The second slot needs no timer or prediction of the interruption length. If a calculation reads changing fields, reuse also requires validating the earlier dependencies and keeping the computation and its settings fixed. Here every input is already in the tuple.

## Computing new views

The specialist memoizes the final swatch per packed sample within the call. If fewer than one in sixteen requests hit on a frame using the memo, the next three new frames bypass it. An exact view repeat ends this bypass early. This heuristic can miss reuse when the texture suddenly becomes uniform. It changes only how an answer is obtained. The memo can retain one entry per distinct sample until the call ends.

The two rounding operations can also be fused exactly. The score is `q = (P + D // 2) // D` and the palette value is `(q + 8) // 17`. Replacing q with the quotient before flooring cannot carry q + 8 across a multiple of 17. The discarded fraction is always less than one, including for negative P. Since D is odd, `D // 2 + 8 * D` equals `(17 * D) // 2`. One rounded division of P by 17D therefore gives the final swatch. If T or the absolute distance to the target is at most 8, the magnitude of P cannot exceed 8D and the offset is zero.

Run `python3 -B check.py` to verify full histories against fresh calls to both stages. The checker also uses unsigned magnitude and remainder arithmetic, explicit palette thresholds, hand-calculated cases and ramps covering all possible signed byte changes.
