# When cancellation meets idle time

Every interval includes its start and excludes its end. In `seams`, idle gaps, an explicit zero and matching positive and negative events all contribute to the same twelve ticks at zero load. In `handoff`, four ticks at each of two opposite levels give a zero integral without any tick at zero.

Each cell in `stripes` contributes six zero ticks and two nonzero ticks. Reversing the cell order leaves these durations unchanged. The two longest timelines test single ticks near shared boundaries and large signed products. In `plateau`, the last quarter lacks one cancelling copy.

The checker recomputes each region from all events covering it, verifies total duration and signed area, and compares three short examples with hand-written traces. Only those traces require tick enumeration.
