# Wind history displays at a garden centre

Several screens draw wind history from the same weather station. Each request is one minute's mean wind speed, stored as an unsigned 16-bit integer in millimetres per second. A frame concatenates the requests from the active screens in display order. Every occurrence needs a pixel height, including repeated readings. There are no mutable settings.

## Overlapping views

The entrance shows the last 90 minutes at every refresh. The patio counter requests the last 30 minutes every second refresh. A comparison strip requests the hour immediately before the latest hour every fourth refresh. The cafe shows every third reading across the last three hours every fifth refresh.

Both streams have 40 refreshes and 5,280 readings. In live mode the history advances one minute per refresh. In archive mode the screens cycle through separate days, each with its own three-hour recording. Screen requests still overlap within a frame, but consecutive frames no longer share the same rolling window. Both streams use synthetic readings with a changing background wind and shorter fluctuations.

## Two rounding steps

The station readout rounds to tenths of a kilometre per hour. The chart gives one pixel per two kilometres per hour, rounding the readout again and stopping at 24 pixels. Both steps round ties up. For example, 264 mm/s is 0.9504 km/h. The readout rounds to 1.0 km/h, so the chart shows one pixel. Rounding the original speed directly to pixels would give zero.

For input x the readout is `(9*x + 125) // 250`. For a height h from 1 through 24 the chart reaches at least h exactly when the readout reaches `20*h - 10`. The first qualifying input is therefore

```text
ceil((250 * (20*h - 10) - 125) / 9)
```

The specialist computes these 24 cutoffs with integer arithmetic and fills the intervals of a 65,536-byte table once per call. It then uses `itemgetter` to read each frame's heights in order. Every frame has at least eight requests, so the result is always a tuple. No future requests are needed to build the scale.

## Transfer and limits

A runtime that recognizes monotone integer conversions followed by a small set of display levels can build one lookup table for the entire calculation. If the input range and monotonicity are guaranteed, it can also find each cutoff by binary search when no inverse formula is available. A sample of increasing outputs alone would not justify that shortcut.

Table construction costs space and writes proportional to the input domain even for a short job. A wider domain can make direct evaluation or caching only requested values preferable. The checks compare full frame results with fresh evaluation on both streams, test rounding boundaries by hand and cover every legal input value.
