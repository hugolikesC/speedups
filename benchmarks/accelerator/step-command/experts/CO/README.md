# Counting subtitle errors by frame phase

At each frame start the display timestamp minus the subtitle timestamp contributes to the signed error. Holding a frame changes this gap by its refresh count times the refresh duration, less one frame duration. Both clocks advance equally over a complete cadence. Each phase therefore contributes the same gap every time it occurs.

Divide the requested frame count by the cadence length. Every phase occurs once per complete cycle. The first remainder phases occur once more. Weight each gap and hold by that count, then advance the frame index and subtitle timestamp directly.

The generated clocks start aligned apart from at most 5,760 delay ticks. Each gap change has magnitude at most 900. Since at most five changes sum to zero, each prefix equals the negative remaining sum and has magnitude at most 1,800. Even 10^15 frames contribute at most 7.56 × 10^18 error ticks. All fields fit signed 64 bits before conversion to big integers.

Work is linear in cadence length with constant space. Unbalanced cadences require accounting for drift.
