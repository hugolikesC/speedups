# Two short searches can cover a whole image

I found no correctness defect by inspection of `native/text/AN/candidate.rs`. I did not run Rust. Every match contains the chosen fragment at its fixed offset. Sorted positions preserve overlaps. Full comparisons reject bucket collisions, and binary searches restrict hits to legal starts for each request. Rare fragments can eliminate most comparisons.

At n = 4096 the image has 16,380 zero bytes on either side of an eight-byte status tag. Three full-image tag searches alone exceed the index threshold. Two 64-byte edge windows ask about zero runs of every length k from 9 through 64. A direct scan tests 98,283 tag starts and 3,192 padding starts, totaling 101,475.

For each k, `by_length` spans both windows and the gap. Its budget resets per length, so one word cannot trigger the dense fallback. Both pads contribute 16,381 − k matches each. That forces at least 1,830,584 full comparisons across the 56 lengths.

If the candidate slice exceeds the sum of legal starts for that word, scan the requested windows directly and charge those starts against the budget. With many overlapping windows and one distant outlier, this can repeat expensive matches while skipping cheap rejections.
