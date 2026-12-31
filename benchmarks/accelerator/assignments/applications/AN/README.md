# Throughput of a two-bin packing carousel

The front bin feeds a packing station while a hopper refills the back bin. Each bin has a fixed load setting in pieces. Packing takes two seconds per piece and rotating the carousel takes five seconds. One tick completes a full bin and the following rotation.

The first two fields give load settings in current position order. The other fields count pieces packed and seconds elapsed since the shift began. A supervisor can use their changes to calculate throughput. The model assumes the back bin always finishes refilling in time.

Every two turns restore the original order and deliver both loads. An odd turn adds the starting front load. Both counters therefore grow linearly. Through 10¹⁵ turns the largest affine offset is five times the turn count, which fits in 53 bits. Settings never exceed 40 pieces, keeping all state values within 57 bits.
