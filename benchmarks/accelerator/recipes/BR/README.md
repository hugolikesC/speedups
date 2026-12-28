# Planning background previews from a changing shot list

A studio has six slots on its preview board. Each save supplies a complete byte manifest plus any changes to approved artwork, finished previews and the worker tile size. The board shows which backgrounds are most widely used and how much rendering each needs. It plans work without submitting any renders.

## From references to a queue

The roster contains 31 distinct layer names in a fixed priority order. Each generated shot lists its visible layers once. The board counts references without weighting by shot length. Names are case sensitive. A token is a maximal run of ASCII letters, digits and underscores. A digit-led run is ignored. Other bytes separate tokens.

`words` returns the six most frequent layer IDs in descending count order. Earlier roster entries break ties, including zero counts. The opening wide shot in each generated manifest supplies more than six names. The direct version translates separators to spaces, counts split tokens and sorts roster IDs stably. Digit-led tokens cannot match a roster name.

The six IDs become distinct requests to `watch`. Field replacements take effect before each board, including edits to layers outside the current six. Each layer has an approved revision with positive pixel dimensions, or no approved artwork. Each preview stores its completed revision, with zero for missing. The watched calculation reads only the fields needed for the current decision.

* Missing approval puts the layer on hold.
* A preview matching the approved revision is ready.
* A stale or missing preview needs the approved dimensions and the current positive tile side.

The `then` step converts these requests into plans. Each board entry pairs the layer name with an action, column count and row count. Hold and ready use two zeros. Rendering uses ceiling division along both axes. A 1,025 by 512 image needs three columns and one row at a tile side of 512.

## Revision patterns and costs

Local saves replace a few neighboring shots or only change preview fields. The word index can retain counts outside the edit. Unchanged dependencies can preserve decisions, and several layers can share one tile calculation. Turnover switches sets, replaces the whole manifest and revises more artwork. Counting afresh can be competitive when little text survives or when maintaining dependencies costs more than evaluating six simple requests.
