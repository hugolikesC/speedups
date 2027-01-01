package main

import (
	"bytes"
	"math/bits"
)

// Early hits favor retiring terms. Shared starts reduce the cost of a trie.
func chooseCJ(files, words [][]byte) int {
	n := len(words)
	if n < 48 || len(files) == 0 {
		return 0
	}

	var prefixes [3][]byte
	samples := min(len(files), len(prefixes))
	used, size := 0, 0
	for i := 0; i < samples; i++ {
		d := files[i*(len(files)-1)/max(1, samples-1)]
		if len(d) != 0 {
			prefixes[used] = d[:min(256, len(d))]
			used++
			size += len(d)
		}
	}
	// Avoid sampling terms when even a separate scan per term looks small.
	if used == 0 || int64(size)*int64(len(files))*int64(n) <= int64(samples)<<18 {
		return 0
	}

	// Rotate among prefixes. The probes cover at most 4 KiB of document data.
	var starts uint64
	width, short, hits := 0, 0, 0
	for i := 0; i < 16; i++ {
		w := words[i*(n-1)/15]
		width += len(w)
		if len(w) <= 3 {
			short++
		}
		key := uint(w[0])
		if len(w) > 1 {
			key = 31*key + uint(w[1])
		}
		starts |= uint64(1) << (key & 63)
		if hits < 4 && bytes.Contains(prefixes[i%used], w) {
			hits++
		}
	}
	// Longer sampled terms raise the threshold for building a trie.
	pressure, choice := n, 0
	if bits.OnesCount64(starts) <= 6 {
		pressure *= 2
	}
	if hits >= 4 {
		pressure, choice = pressure+n, 2
	}
	if short >= 4 {
		pressure, choice = pressure+n/2, 2
	}
	if pressure >= 256+width {
		return 1
	}
	return choice
}
