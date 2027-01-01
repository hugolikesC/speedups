package main

import "math/bits"

// Diverse triples suggest more selective anchors for strided search.
// Allow more terms when long, dissimilar words would make a costly trie.
func chooseAS(files, words [][]byte) int {
	const sample, base = 32, 128
	n := len(words)
	if len(files) == 0 || n < sample {
		return 0
	}
	if n >= base+4*sample*10 { // Maximum budget, even with no repeated triples.
		return 1
	}

	var seen [32]uint64
	short, size := 0, 0
	for i := 0; i < sample; i++ {
		w := words[i*(n-1)/(sample-1)]
		if len(w) <= 4 {
			short++
		}
		if n < base { // Only lengths matter below the minimum trie threshold.
			continue
		}
		size += min(len(w), 64)
		// Inspect up to two triples at each end, counting each position once.
		for j := 0; j+2 < len(w); j++ {
			if j == 2 && len(w) > 6 {
				j = len(w) - 4
			}
			v := uint32(w[j])<<16 | uint32(w[j+1])<<8 | uint32(w[j+2])
			h := v * 0x9e3779b1 >> 21
			seen[h>>6] |= uint64(1) << (h & 63)
		}
	}
	if n >= base {
		rich := 0
		for _, mask := range seen {
			rich += bits.OnesCount64(mask)
		}
		// Each occupied bucket adds 2 to 10 terms, scaled by mean capped length.
		if n >= base+2*rich+rich*size/(8*sample) {
			return 1
		}
	}
	if short >= sample/4 { // Short words limit the stride. Try adjacent pairs.
		return 2
	}
	return 0
}
