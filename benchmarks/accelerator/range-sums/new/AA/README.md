# Preview frames for alternate timeline trims

An editor is exploring a highlight clip with a freeze frame and a slower follow-through. The preview queue includes every nonempty contiguous trim and every possible freeze marker within that trim. Both trim endpoints are included. Choosing the last frame first, then the marker, then the first frame visits each edit once.

A playback preset specifies how many times each moving source frame appears before and after the marker. The marker contributes exactly the hold duration, even at an endpoint. A trim containing just one frame therefore produces only the hold.

The result counts output frames across all previews. It can help size a review queue at a fixed playback rate. The model assumes whole-frame repeats and separate renders. It excludes audio, interpolation, shared preview caches and differences in encoding cost per frame.
