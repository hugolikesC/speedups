# Seeking a sprite within a clip

Frames in each clip occupy consecutive positions. Its last frame leads to the first or middle pose of the sheet's cycle. The result gives the new frame and signed displacement in sixteenths of a pixel.

For dense batches, one scan identifies clip boundaries. Prefix sums give the displacement through the end of a clip. After the jump, adding the entry phase to the remaining ticks and dividing by the period gives complete turns and a final phase. The total includes the motion of those turns and the final prefix, less the prefix preceding entry. This costs O(n + m) time and O(n) extra space.

Sparse previews inspect at most two clips of up to sixteen frames each. Opposite sway in the two halves cancels over a turn. An odd middle frame contributes only the mean velocity. This shortcut requires the generated motion profile. Batches where every preview lasts at most four ticks use direct playback.
