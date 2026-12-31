# Skipping gaps between calibration patches

I found no correctness defect in `native/text/V/candidate.rs` by inspection. I did not run Rust. Direct comparisons include overlapping starts. The byte-pair shortcut checks complete words only after confirming that every position of the chosen pair was saved.

For the remaining requests, Aho-Corasick records the longest match at each byte. Repeated longest matches between boundaries share one walk through their matching suffixes. Subtracting cumulative counts at `l + m - 1` from those at `r` keeps exactly the exclusive ends of length-m matches inside the window.

A camera checks saturated runs of 1 through 16 pixels in 48 overlapping windows across three patches. Each of the 768 requests covers 128 bytes. The 6,528 pattern bytes fall below the pair-index threshold. At n = 4,096, V allocates 25,321 boundary slots and advances the automaton across 25,320 bytes.

Merging windows in start order and concatenating the covered spans reduces the scan to 744 bytes. Translate endpoints by subtracting omitted gaps. New matches crossing a seam cannot fit any translated window. The Python checks verify identical slices even where such matches appear. Sorting unordered requests and copying covered bytes could outweigh the savings when gaps are short.
