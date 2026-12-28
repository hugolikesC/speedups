# Isometric tile editor cutaway faces

An editor previews the two camera-facing sides of each tile. A second pass draws the brush outline, so a face can appear more than once. Each request needs the number of pixel rows to draw. Painting the ground under an upper storey can leave the preview unchanged until the user lowers the cutaway plane.

## Data and drawing rules

The rectangular patch has positive dimensions `cols` and `rows`. Their product n stays fixed between 1 and 62, even on a reshape. Tile indices run from 0 to n−1 in row-major order. Heights use quarter pixels. Each tile i has a `base_i` height from 0 to 31 and a `top_i` of either 0 for absent or 32 to 127 for the absolute height of an optional upper storey. A `cut` from 31 to 127 shows a storey in full if its top is at or below the plane. Otherwise the ground alone is visible.

Apply the whole batch of replacements before drawing. Item 2i or 2i+1 selects side 0 or 1 on tile i. Add the side to `turn` modulo four to select east, south, west or north in that order. The exterior has height zero. An empty tile scores zero immediately. Otherwise the score is the tile height minus its selected neighbor's height. Clip the score at zero and round up to whole pixels. Return all answers in request order with duplicates intact.

For example, ground at 8 and an upper storey at 48 face a neighbor at 4. Raising the cut from 47 to 48 changes the exposed height from 4 to 44 quarter pixels, so the display needs 11 rows instead of 1. The ground can now change without affecting this face. A camera turn can make the same item depend on a different neighbor.

The ordinary sequence mixes narrow brush strokes, cursor motion, turns and occasional cut changes on an 8 by 6 patch. The adverse sequence orbits a 10 by 6 patch with many upper storeys, sweeps the cut every turn and periodically pastes a rectangular block.

## Specialist

Keep the latest fields and a vector of visible heights. Resolve every height initially and whenever the cut changes. Otherwise revisit the owners of edited tile fields. Even a hidden ground edit is stored. Compare the resolved integer with the previous height and mark only changed tiles in each existing view.

Build a view for an orientation on first use. It records both endpoints of every requested side the patch can have, a list of incident sides per tile and the pixel result for each side. A shape change discards all views. Inactive views accumulate changed tiles until used again. An untouched side still has its original endpoints and both endpoint heights are unchanged since that view's last draw. Updating every side incident to a marked tile therefore suffices. A side touched twice gets the same final value each time.

A tile affects at most four sides per view. Once half the tiles are marked, the upper bound on incident visits reaches the full 2n sides, so the implementation makes a flat pass. An exterior sentinel and a table for differences from −127 to 127 remove boundary and rounding decisions from these updates. Subtracting a neighbor even for an empty tile is safe because every nonpositive difference maps to zero. Gather the results by item, reusing the previous immutable tuple only for an unchanged view with equal requests.

Each of up to four views costs linear setup and storage in n, plus references to its last request and reply. A cut change scans all n tiles. Sparse repairs still pay for marking inactive views and gathering ordered replies. Many different cuts, repeated reshapes or requests for very few distinct faces can make the tables poor investments.

## Transfer to a shared runtime

Expose a pure intermediate calculation such as visible height, keyed by tile, so many faces can share one evaluation. After a batch, refresh the intermediate's dependency links even when its answer stays equal. Advance its output version only on an observable change, using exact equality on immutable results. A turn toward an equally tall neighbor illustrates why the new links matter. The next edit to that neighbor must reach the face. A runtime can also keep a bounded set of branches indexed by a recurring selector and defer repairs to the next use of each branch. Opaque computations without exposed intermediates offer less sharing. Where equality is unsafe, invalidate conservatively.

## Checks

Run `python3 -B check.py`. Fresh scoring and a separate coordinate calculation check every request. The checks include reversed input and request orders, saved replies, two hand examples, a turn between equal neighbors, hidden edits and one-dimensional reshapes.

With seed 1, after the initial frame, 55 of 242 candidate tile visits in the ordinary stream and 551 of 2,100 in the adverse stream changed visible height. The check counts each tile once per frame if its fields were edited or the cut changed. These counts describe opportunities to stop propagation. They exclude view setup, incident visits and output construction.
