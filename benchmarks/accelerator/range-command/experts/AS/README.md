# Storage for simulated frame gaps

Each window has three nonempty segments. Visible frames precede and
follow a missing run. Reserving one frame per segment leaves n minus
three frames to distribute among the segments and two outside margins.
This gives C(n+1, 4) headers. Marking one missing frame splits the run
and gives C(n+2, 5) rows. Marking a visible frame as well splits either
side and gives 2 C(n+3, 6) scores.

Through 2,700 frames the solver divides each count exactly before
applying byte sizes. Even the largest layout stays below 8.7 quintillion
bytes and fits signed 64 bits.
Larger clips share a four-factor product in arbitrary precision.
Above one billion frames the solver also widens the paired factors
and combined weight before multiplication.

The operation count is constant. The result assumes the specified
packed layouts and excludes padding, compression and frame data.
The independent control interpolates from seven small clips grouped
by window length and gap length.
