package main

import "bytes"

const longCR = 512

// Each length bucket links only first occurrences. Mixed lengths are
// cheap, but many distinct short lines of one size take quadratic work.
func repeatCR(lines [][]byte, first *[128]uint8) {
	var head, next [128]uint8
	hasLong := false
short:
	for i, s := range lines {
		if len(s) >= longCR {
			hasLong = true
			continue
		}
		bucket := len(s) & 127
		for link := head[bucket]; link != 0; link = next[link-1] {
			if bytes.Equal(s, lines[link-1]) {
				first[i] = link - 1
				continue short
			}
		}
		first[i] = uint8(i)
		next[i], head[bucket] = head[bucket], uint8(i+1)
	}
	if hasLong {
		resolveLongCR(lines, first)
	}
}

// For unequal contents the interval [lo, hi) always contains a differing
// byte. Halving it bounds the cost even for very long common prefixes.
func cutCR(a, b []byte) int {
	last := len(a) - 1
	if a[last] != b[last] {
		return last
	}
	if a[0] != b[0] {
		return 0
	}
	if bytes.Equal(a, b) {
		return -1
	}
	lo, hi := 1, last
	for hi-lo > 1 {
		mid := (lo + hi) / 2
		if bytes.Equal(a[lo:mid], b[lo:mid]) {
			lo = mid
		} else {
			hi = mid
		}
	}
	return lo
}

type branchCR struct {
	at                  uint32
	value, match, other uint8
}

// A split preserves the route to every prior match. Even a skewed tree
// costs only one byte per branch and at most one full comparison per line.
func resolveLongCR(lines [][]byte, first *[128]uint8) {
	// Zero is empty. A branch is numbered by the later line that
	// created it (1..127). The high bit identifies a leaf (128..255).
	const leafCR = 128
	var roots [128]uint8
	var nodes [128]branchCR
	for i, s := range lines {
		if len(s) < longCR {
			continue
		}
		first[i] = uint8(i)
		slot := &roots[len(s)&127]
		for *slot != 0 && *slot < leafCR {
			node := &nodes[*slot]
			at := int(node.at)
			if at < len(s) && s[at] == node.value {
				slot = &node.match
			} else {
				slot = &node.other
			}
		}
		match, other := *slot, uint8(leafCR+i)
		if match == 0 {
			*slot = other
			continue
		}
		pivot := lines[match-leafCR]
		// For unequal lengths only the longer line has a byte at the cut.
		if len(pivot) < len(s) {
			pivot, s = s, pivot
			match, other = other, match
		}
		at := len(s)
		if len(pivot) == len(s) {
			at = cutCR(pivot, s)
			if at < 0 {
				first[i] = match - leafCR
				continue
			}
		}
		nodes[i] = branchCR{uint32(at), pivot[at], match, other}
		*slot = uint8(i)
	}
}
