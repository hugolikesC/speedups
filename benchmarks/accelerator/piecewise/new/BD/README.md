# Allocating media transfers for a review reel

A studio stages a reel of n equal-duration segments for playback. To allocate transfer capacity, it treats every nonempty contiguous clip as equally likely to be requested for editing. Segment x can appear in any clip starting at or before x and ending at or after x. That gives (x + 1)(n − x) choices. Segments meeting the demand threshold get original footage. The rest get smaller preview copies.

The first and last segments carry a full index, with one copy for a single-segment reel. Interior segments carry compact metadata. The first batch incurs an express surcharge and subsequent batches earn a bulk discount.

All transfers finish before playback. Each segment waits x slots before use. The total adds transfer credits per MiB and storage credits per MiB per slot for both footage and metadata. The model assumes fixed sizes, uninterrupted playback and ample staging space.
