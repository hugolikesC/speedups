# Paper feed on a roll-fed label press

The state records pending small and wide repeats, finished labels, cumulative paper feed and longitudinal waste. Both lengths are in millimetres. A repeat prints one label in each lane across the web. Opening totals include earlier work.

One tick is a press run. The scheduled layout consumes its entire queue at cutoff. New requests for both layouts arrive afterward. Multiply the old queue by the lane count for finished labels, by the repeat pitch for feed and by the gap between labels for waste. The alignment strip adds to both lengths. A layout change needs a longer strip.

At most 470 repeats arrive per run. Each prints once and consumes at most 101 millimetres. The strip adds at most 1,323 millimetres per run, so totals grow at most linearly. The loop replays the sheet in order. The model assumes unlimited stock and ignores downtime, side trim and rejects.
