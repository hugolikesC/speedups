package main

import "math/bits"

// Repeated pairs can make anchors less selective, favoring the trie sooner.
// Rich input may favor strides, or the pair index for many short words.
func chooseBU(files, words [][]byte) int {
	n, m := len(words), len(files)
	if m == 0 || n < 64 {
		return 0
	}
	if n >= 1024 { // Even the largest adjusted threshold is 512 * 2.
		return 1
	}
	// Sample at most 32 adjacent pairs in each of eight disjoint regions.
	// A file spans 16 units. Clip each region to its midpoint file.
	var seen [16]uint64
	total := 0
	for i := range 8 {
		center := (2*i + 1) * m
		file := files[center/16]
		last := max(0, len(file)-1)
		lo := max(0, center%16-m) * last / 16
		hi := min(16, center%16+m) * last / 16
		size := min(32, hi-lo)
		start := lo + (hi-lo-size)*(2*i+1)/16
		total += size
		for j := start; j < start+size; j++ {
			key := uint32(file[j])<<8 | uint32(file[j+1])
			h := (key * 2654435769) >> 22
			seen[h>>6] |= 1 << (h & 63)
		}
	}
	// Long words make the trie expensive to construct. Very short ones
	// limit stride, but single bytes alone cannot benefit from pair probes.
	weight, short := 64, 0
	for i := range 32 {
		length := len(words[(2*i+1)*n/64])
		if length >= 16 {
			weight += 2
		} else if length <= 4 {
			weight--
			if length > 1 {
				short++
			}
		}
	}
	limit := 320 // Midpoint of the heuristic 128 to 512 word range.
	if total >= 64 {
		occupied := 0
		for _, mask := range seen {
			occupied += bits.OnesCount64(mask)
		}
		limit = 128 + 384*occupied/total
		if short >= 8 && occupied*4 >= total*3 && n < limit {
			return 2
		}
	}
	if 64*n >= weight*limit {
		return 1
	}
	return 0
}
