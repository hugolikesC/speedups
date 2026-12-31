# Running summaries for a sensor display

Inspection of `native/span/BU/candidate.rs` revealed no correctness defect. For widths of at least 16, eight independent lanes cover complete blocks. A scalar loop handles leftovers and shorter slices. Each requested position contributes once. Empty slices preserve the native sentinels in `FORMAT.md`. Every partial sum has magnitude at most 2^48, so widening before wrapping addition preserves the exact result. BU avoids index setup and uses constant scratch space.

An eight-hertz pressure monitor plots running statistics over the last minute. At 4,096 seconds, all 481 requests differ. Widths from zero through 480 require 115,440 input visits in BU. The 465 wider windows each require eight lane merges. All 128 sampled requests differ, so `native/planner.rs` skips grouping. Its threshold of 4 × 32,768 + 24 × 481 = 142,616 selects `span_0` here. The reviewed files do not establish its mapping to BU.

When the left endpoint stays fixed and the right endpoint advances, fold only the new suffix into the previous statistics. Restart on a changed left endpoint or retreat. Python checks matched fresh slices after each of 480 single-value updates. Both methods emit 481 answers. Scattered short windows would pay endpoint checks with little reuse. I did not compile or time the Rust code.
