package main

import "bytes"

// A leaf is the first position of a distinct line, numbered 0 through 127.
// A link with its high bit set refers to a split introduced at that position.
type splitNodeG struct {
	at        uint32
	cut       byte
	low, high uint8
}

// Unequal lines of the same length have a differing byte in [lo,hi).
// Halve that interval with comparisons of geometrically decreasing size.
func differenceG(a, b []byte) int {
	lo, hi := 0, len(a)
	if a[0] != b[0] {
		return 0
	}
	if a[hi-1] != b[hi-1] {
		return hi - 1
	}
	for hi-lo > 16 {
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

// repeatG groups by exact length, then routes equal lines to the same leaf.
// This avoids comparing long shared prefixes against many earlier lines.
// Ordered differences can skew a tree, and lengths spaced 128 apart can
// cluster, but these costs involve single bytes and lengths only.
func repeatG(lines [][]byte, first *[128]uint8) {
	if len(lines) <= 3 {
		for i, line := range lines {
			first[i] = uint8(i)
			for j := 0; j < i; j++ {
				if bytes.Equal(line, lines[j]) {
					first[i] = uint8(j)
					break
				}
			}
		}
		return
	}

	var groups [128]struct{ sample, root uint8 }
	var nodes [128]splitNodeG
	for i, line := range lines {
		id := uint8(i)
		first[i] = id
		// Sample stores a one-based index. At most i slots are occupied,
		// so probing always stops even for 128 different lengths.
		h := len(line) & 127
		for groups[h].sample != 0 && len(lines[groups[h].sample-1]) != len(line) {
			h = (h + 1) & 127
		}
		if groups[h].sample == 0 {
			groups[h].sample, groups[h].root = id+1, id
			continue
		}

		link := &groups[h].root
		for *link >= 128 {
			s := &nodes[*link-128]
			if line[s.at] < s.cut {
				link = &s.low
			} else {
				link = &s.high
			}
		}
		old := *link
		prev := lines[old]
		if bytes.Equal(line, prev) {
			first[i] = old
			continue
		}
		if i+1 == len(lines) {
			return
		}

		// Replace just this leaf. An observed difference separates the
		// two lines permanently. Every future hit still checks all bytes.
		at := differenceG(line, prev)
		a, b := line[at], prev[at]
		low, high := id, old
		if a > b {
			low, high = old, id
		}
		cut := byte((int(a) + int(b) + 1) / 2)
		nodes[id] = splitNodeG{uint32(at), cut, low, high}
		*link = 128 + id
	}
}
