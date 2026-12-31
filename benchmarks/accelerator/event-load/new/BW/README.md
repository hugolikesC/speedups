# Counting text cells across subtitle tracks

A video editor reviews dialogue, a translation and sound descriptions in parallel panels. The result gives the number of ticks spent at each combined count of visible text cells. A cue contributes from its opening tick up to the tick when it disappears. Gaps with no text count toward zero.

Each scene has three to eight utterances before a longer pause. Longer lines generally stay visible longer. The translation sometimes starts a few frames late or splits across two consecutive pages. Some scenes open with an overlapping sound description. A final scene can be incomplete to meet the requested cue count.

The export groups cues by track. Rounding each source frame to the nearest reporting tick preserves shared boundaries but can collapse short cues. Cell counts ignore font metrics and rendering costs. The direct method scans a difference array and needs space proportional to the horizon.
