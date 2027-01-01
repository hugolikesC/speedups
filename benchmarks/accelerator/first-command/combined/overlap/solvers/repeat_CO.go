package main

import "bytes"

// A leaf is an original index. An internal link is 128 plus the index
// that introduced the split. Both children describe the same line length.
type cutCO struct {
	at               uint32
	pivot, low, high uint8
}

// For equal lengths return any differing position, or -1 for equal content.
// Try the tail and middle before scanning a long common prefix. On a miss,
// halve the known unequal interval until a short scalar search suffices.
func differenceCO(a, b []byte) int {
	hi := len(a)
	if hi > 32 {
		if a[hi-1] != b[hi-1] {
			return hi - 1
		}
		if a[hi/2] != b[hi/2] {
			return hi / 2
		}
	}
	if bytes.Equal(a, b) {
		return -1
	}
	lo := 0
	for hi-lo > 32 {
		mid := (lo + hi) / 2
		if bytes.Equal(a[lo:mid], b[lo:mid]) {
			lo = mid
		} else {
			hi = mid
		}
	}
	for a[lo] == b[lo] {
		lo++
	}
	return lo
}

// Different lengths usually need no byte reads. Within one length,
// each new distinction becomes a branch, so even lines with a long
// shared beginning compare against just one full candidate. Sorted
// changes at successive positions can still make a long chain of cuts.
func repeatCO(lines [][]byte, first *[128]uint8) {
	// With at most two lines no later lookup can use a split.
	if len(lines) <= 2 {
		first[0] = 0
		if len(lines) == 2 {
			first[1] = 1
			if bytes.Equal(lines[0], lines[1]) {
				first[1] = 0
			}
		}
		return
	}
	var heads, next, roots [128]uint8
	var cuts [128]cutCO
	for i, line := range lines {
		// The length lists use one-based indices, with zero for empty.
		bucket := len(line) % len(heads)
		group := heads[bucket]
		for group != 0 && len(lines[group-1]) != len(line) {
			group = next[group-1]
		}
		if group == 0 {
			next[i], heads[bucket] = heads[bucket], uint8(i+1)
			roots[i], first[i] = uint8(i), uint8(i)
			continue
		}

		link := &roots[group-1]
		for *link >= 128 {
			cut := &cuts[*link-128]
			if line[cut.at] < cut.pivot {
				link = &cut.low
			} else {
				link = &cut.high
			}
		}
		old := lines[*link]
		at := differenceCO(old, line)
		if at < 0 {
			// A match leaves the original index in place.
			first[i] = *link
			continue
		}
		first[i] = uint8(i)
		// The rounded-up midpoint strictly separates these two bytes.
		pivot := uint8((int(old[at]) + int(line[at]) + 1) / 2)
		low, high := *link, uint8(i)
		if line[at] < pivot {
			low, high = high, low
		}
		cuts[i] = cutCO{uint32(at), pivot, low, high}
		*link = 128 + uint8(i)
	}
}
