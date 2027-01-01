package main

import "bytes"

const shortLimitAY = 256

// Length buckets suit varied short records. Only distinct rows enter a
// chain, but many distinct rows of one length can take quadratic work.
func repeatAY(lines [][]byte, first *[128]uint8) {
	if len(lines) == 1 {
		first[0] = 0
		return
	}
	var head [shortLimitAY]uint8
	var next [128]uint8
	start, large := len(lines), 0
rows:
	for i, row := range lines {
		first[i] = uint8(i)
		n := len(row)
		if n >= shortLimitAY {
			start = min(start, i)
			large++
			continue
		}
		// A link is one plus the index. Zero terminates the chain.
		for link := head[n]; link != 0; link = next[link-1] {
			if bytes.Equal(row, lines[link-1]) {
				first[i] = link - 1
				continue rows
			}
		}
		next[i], head[n] = head[n], uint8(i+1)
	}
	if large > 1 {
		longAY(lines, first, start)
	}
}

// A zero cut splits lengths. A positive cut separates two unequal bytes.
type forkAY struct {
	at             int32
	cut, low, high uint8
}

func (f *forkAY) linkAY(row []byte) *uint8 {
	if len(row) > int(f.at) && (f.cut == 0 || row[f.at] >= f.cut) {
		return &f.high
	}
	return &f.low
}

// For equal lengths, bisect a known mismatching interval. The extra
// comparisons cover at most a geometric series of shorter prefixes.
func mismatchAY(a, b []byte) int {
	lo, hi := 0, len(a)-1
	if a[hi] != b[hi] {
		return hi
	}
	if bytes.Equal(a, b) {
		return -1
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

// With long shared prefixes, compare only one candidate per lookup.
// A miss splits its leaf. Skew can still produce a deep decision tree.
func longAY(lines [][]byte, first *[128]uint8, start int) {
	var forks [128]forkAY
	root := uint8(start)
	for i := start + 1; i < len(lines); i++ {
		row := lines[i]
		if len(row) < shortLimitAY {
			continue
		}
		link := &root
		// Leaf values are original indices. The high bit marks a fork.
		for *link >= 128 {
			link = forks[*link-128].linkAY(row)
		}
		old := lines[*link]
		f := &forks[i]
		if len(row) != len(old) {
			f.at = int32((len(row) + len(old) - 1) / 2)
		} else {
			at := mismatchAY(row, old)
			if at < 0 {
				first[i] = *link
				continue
			}
			f.at = int32(at)
			f.cut = uint8((int(row[at]) + int(old[at]) + 1) / 2)
		}
		*f.linkAY(old) = *link
		*f.linkAY(row) = uint8(i)
		*link = 128 | uint8(i)
	}
}
