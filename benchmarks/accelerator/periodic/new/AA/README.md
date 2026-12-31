# Alternating sample windows on a digitizer

A load test alternates stereo and mono capture windows, each lasting two to five ticks. One tick submits a batch of frames. The batch size increases by a fixed amount each tick. A repeating test pattern discards a few frames. Each remaining frame contributes two scalar samples in stereo and one in mono.

The state holds the next batch size, a cumulative sample counter, its last two boundary readings in chronological order and a running score. Logging begins after a mono warm-up. At each boundary the newest stereo and mono totals come from consecutive counter differences. The score adds the stereo total times the mono duration minus the mono total times the stereo duration, in sample-ticks. Adjacent comparisons share one window.

Fixed window lengths keep each increment linear in elapsed ticks. Counter readings and score grow at most quadratically. The model excludes saturation and unpredictable losses.
