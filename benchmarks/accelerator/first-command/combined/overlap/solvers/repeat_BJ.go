package main

import "bytes"

const shortBJ, leafBJ = 512, 128

// Bucket first occurrences by length for short, varied lines. Links store
// index plus one. Many distinct lines of one size can take quadratic checks.
func repeatBJ(lines [][]byte, first *[128]uint8) {
	var head, older [128]uint8
	start := len(lines)
next:
	for i, line := range lines {
		if len(line) > shortBJ {
			start = min(start, i)
			continue
		}
		bucket := len(line) & 127
		for k := head[bucket]; k != 0; k = older[k-1] {
			if bytes.Equal(line, lines[k-1]) {
				first[i] = k - 1
				continue next
			}
		}
		first[i] = uint8(i)
		older[i], head[bucket] = head[bucket], uint8(i+1)
	}
	if start < len(lines) {
		longBJ(lines, first, start)
	}
}

type splitBJ struct {
	pos              uint32
	pivot, low, high uint8
}

// Each length has a decision tree. Equal lines follow identical byte tests.
// A skewed tree can visit many positions but compares just one leaf.
func longBJ(lines [][]byte, first *[128]uint8, start int) {
	var tree [128]splitBJ
	var sizes [128]uint32
	var roots [128]uint8
	for i := start; i < len(lines); i++ {
		line := lines[i]
		if len(line) <= shortBJ {
			continue
		}
		id := uint8(i)
		first[i] = id
		// At most 127 earlier lengths, so a free slot always exists.
		g := len(line) & 127
		for sizes[g] != 0 && sizes[g] != uint32(len(line)) {
			g = (g + 1) & 127
		}
		if sizes[g] == 0 {
			sizes[g], roots[g] = uint32(len(line)), leafBJ+id
			continue
		}
		// The high bit distinguishes leaves from internal node indices.
		link := &roots[g]
		for *link < leafBJ {
			node := &tree[*link]
			if line[node.pos] <= node.pivot {
				link = &node.low
			} else {
				link = &node.high
			}
		}
		j := *link - leafBJ
		old := lines[j]
		pos := differenceBJ(line, old)
		if pos < 0 {
			first[i] = j
			continue
		}
		pivot := uint8((int(line[pos]) + int(old[pos])) / 2)
		low, high := *link, leafBJ+id
		if line[pos] < old[pos] {
			low, high = high, low
		}
		tree[id] = splitBJ{uint32(pos), pivot, low, high}
		*link = id
	}
}

// For long common prefixes, find a distinguishing position by halving
// a known unequal interval. Only full equality permits answer reuse.
func differenceBJ(a, b []byte) int {
	lo, hi := 0, len(a)
	if a[hi-1] != b[hi-1] {
		return hi - 1
	}
	if a[0] != b[0] {
		return 0
	}
	if bytes.Equal(a, b) {
		return -1
	}
	for hi-lo > 1 {
		mid := (lo + hi) / 2
		if bytes.Equal(a[mid:hi], b[mid:hi]) {
			hi = mid
		} else {
			lo = mid
		}
	}
	return lo
}
