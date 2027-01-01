package main

import "bytes"

const shortAE = 256

// One-based chains of distinct short reports favor varied lengths.
// Many distinct values of one size can require quadratic comparisons.
func repeatAE(lines [][]byte, first *[128]uint8) {
	var head [shortAE]uint8
	var next [128]uint8
	start := len(lines)
	for i, line := range lines {
		n := len(line)
		if n >= shortAE {
			start = min(start, i)
			continue
		}
		id := head[n]
		for id != 0 && !bytes.Equal(line, lines[id-1]) {
			id = next[id-1]
		}
		if id == 0 {
			id = uint8(i + 1)
			next[i], head[n] = head[n], id
		}
		first[i] = id - 1
	}
	if start < len(lines) {
		wideAE(lines, first, start)
	}
}

// Codes below 128 denote original positions, higher codes denote splits.
type splitAE struct {
	offset         int32
	cut, low, high uint8
}

func wideAE(lines [][]byte, first *[128]uint8, start int) {
	var group, root [128]uint8
	var tree [127]splitAE
	used := 0
	for i := start; i < len(lines); i++ {
		line := lines[i]
		if len(line) < shortAE {
			continue
		}
		// At most 127 earlier lines means at least one free slot.
		g := len(line) % 128
		for group[g] != 0 && len(lines[group[g]-1]) != len(line) {
			g = (g + 1) % 128
		}
		first[i] = uint8(i)
		if group[g] == 0 {
			group[g], root[g] = uint8(i+1), uint8(i)
			continue
		}
		link := &root[g]
		for *link >= 128 {
			node := &tree[*link-128]
			if line[node.offset] < node.cut {
				link = &node.low
			} else {
				link = &node.high
			}
		}
		old := lines[*link]
		k := differenceAE(line, old)
		if k < 0 {
			first[i] = *link
			continue
		}
		// Split only this leaf. Equal lines always follow the same path.
		cut := byte((int(line[k]) + int(old[k]) + 1) / 2)
		low, high := *link, uint8(i)
		if line[k] < cut {
			low, high = high, low
		}
		tree[used] = splitAE{int32(k), cut, low, high}
		*link = 128 + uint8(used)
		used++
	}
}

// For long shared prefixes, scan from the end and bisect one differing block.
func differenceAE(a, b []byte) int {
	for hi := len(a); hi > 0; {
		lo := max(0, hi-4096)
		if bytes.Equal(a[lo:hi], b[lo:hi]) {
			hi = lo
			continue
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
	return -1
}
