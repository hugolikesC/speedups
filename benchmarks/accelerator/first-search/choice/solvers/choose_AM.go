package main

import "math/bits"

// chooseAM uses the diversity of a few short spans to estimate how often
// unrelated terms might compete for the same byte pair.
func chooseAM(files, words [][]byte) int {
	n := len(words)
	if n < 32 || len(files) == 0 {
		return 0
	}

	// Spread the spans across files and offsets. Consecutive bytes within
	// a span avoid repeatedly sampling one field of a fixed-width record.
	var seen [4]uint64
	sampled := 0
	scale := min(16, len(files))
	for i := 0; i < 16; i++ {
		f := files[(i*(len(files)-1)+7)/15]
		// Shrink the span when several probes share a small file.
		take := min(8, len(f)*scale/16)
		start := (len(f) - take) * ((5 * i) & 15) / 15
		for _, b := range f[start : start+take] {
			seen[b>>6] |= uint64(1) << (b & 63)
		}
		sampled += take
	}
	if sampled < 64 {
		return 0
	}
	distinct := 0
	for _, mask := range seen {
		distinct += bits.OnesCount64(mask)
	}

	width, short := 0, 0
	for i := 0; i < 16; i++ {
		size := len(words[(i*(n-1)+7)/15])
		width += min(32, max(4, size))
		if size <= 3 {
			short++
		}
	}

	// With 128 sampled bytes the trie threshold is 64 terms plus
	// distinct² times the clipped mean length divided by 32. Long terms
	// cost more to insert and offer more chances to find a rare anchor.
	if (n-64)*4*sampled >= distinct*distinct*width {
		return 1
	}
	if short >= 4 { // Many short terms restrict the strided search.
		return 2
	}
	return 0
}
