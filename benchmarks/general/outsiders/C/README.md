# Progressive reveals for chart layers

A chart player brings marks onto the screen at a steady rate. A mark stays visible through the last frame. The player stores each frame’s number of additions as an unsigned LEB128 integer. It also needs the total number of marks drawn over the animation to budget a full redraw on every frame.

This uses target C’s `index` operation. Each pair gives a nonnegative number of marks M and a positive number of frames F. On frame j, numbered from one, exactly `floor(jM/F)` marks are visible. Each result contains the encoded additions in playback order and the sum of the visible counts. For 13 marks over five frames the additions are 2, 3, 2, 3, 3. The visible counts are 2, 5, 7, 10, 13, giving 37 draws.

## Two playback settings

The ordinary case generates four to six charts. Each chart reveals a point cloud, sampled series and annotation layer over the same 2.5 to 6 seconds at 60 frames per second. Sparse annotations can leave many frames with no additions. A dense layer can add hundreds of points in a frame. The cumulative total measures redrawing work, and the tracks cover a wider range of densities than dividing large files into row groups.

The adverse case prepares 120 to 190 miniature charts for a gallery. Hover previews last 150 to 700 milliseconds at 24 frames per second, rounded to the nearest frame. Each has 8 to 96 marks. Per-track setup and allocation can dominate such short schedules.

## Specialist

`special` handles complete ramps starting at zero. Divide M by F. Call the encoded quotient the low token and the encoded next integer the high token. The remainder gives the count of highs. Let z and h be the counts of lows and highs. Repeat the following reductions while both counts are positive.

* When lows are more numerous or tied, the run of lows immediately before high j has length `ceil(jz/h) - ceil((j-1)z/h)`. Each such run contains at least `z // h` lows. Attach that many to the front of the high token and replace z by its remainder modulo h.
* When highs are more numerous, the run of highs immediately after low j has length `floor(jh/z) - floor((j-1)h/z)`. Attach `h // z` highs to the end of the low token and replace h by its remainder modulo z.

Each reduction leaves the same rounding rule on the smaller counts. Repeat the surviving token as many times as its count specifies. This count is also the greatest common divisor g of M and F. The remainders of `jM` modulo F visit every multiple of g below F exactly g times. Subtracting their sum before division gives the draw count `(M*(F+1) - F + g) // 2`.

The method takes logarithmically many integer reductions and still constructs every output byte. It handles changes in token width. A partial playback starting from an arbitrary phase or a renderer that redraws only changed marks would need different accounting.

Run `python3 -B check.py path/to/trial.py` with a trusted copy of the target and Python 3.10 or newer. The checker compares all four implementations, decodes every frame, checks minimal encodings and verifies the cumulative totals.
