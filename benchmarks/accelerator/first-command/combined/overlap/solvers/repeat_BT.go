package main

import "bytes"

// Short requests use one-based chains of distinct lines by length.
// Varied lengths are cheap. One crowded chain can cost quadratic work.
func repeatBT(lines [][]byte, first *[128]uint8) {
	var heads [256]uint8
	var next, large [128]uint8
	count := 0
	for i, p := range lines {
		if len(p) >= len(heads) {
			large[count] = uint8(i)
			first[i] = uint8(i)
			count++
			continue
		}
		h := heads[len(p)]
		for h != 0 && !bytes.Equal(p, lines[h-1]) {
			h = next[h-1]
		}
		if h == 0 {
			next[i] = heads[len(p)]
			h = uint8(i + 1)
			heads[len(p)] = h
		}
		first[i] = h - 1
	}
	if count > 1 {
		groupBT(lines, first, large[:count])
	}
}

// Split on length when at is negative, otherwise on one differing byte.
// Lengths and positions are bounded by 32 MiB. Missing bytes go left.
type branchBT struct {
	at                 int32
	pivot, left, right uint8
}

func (b *branchBT) highBT(p []byte) bool {
	if b.at < 0 {
		return len(p) >= int(-b.at)
	}
	return int(b.at) < len(p) && p[b.at] >= b.pivot
}

// A difference near the end can distinguish long common prefixes cheaply.
// Otherwise check equality once and bisect a known unequal region.
func differenceBT(p, q []byte) int {
	lo, hi := 0, len(p)
	if !bytes.Equal(p[hi-16:], q[hi-16:]) {
		lo = hi - 16
	} else if bytes.Equal(p, q) {
		return -1
	}
	for hi-lo > 16 {
		mid := (lo + hi) / 2
		if bytes.Equal(p[lo:mid], q[lo:mid]) {
			lo = mid
		} else {
			hi = mid
		}
	}
	for p[lo] == q[lo] {
		lo++
	}
	return lo
}

// Equal lines reach the same leaf, which holds the first occurrence.
// Even a skewed tree selects only one potentially long line to compare.
func groupBT(lines [][]byte, first *[128]uint8, order []uint8) {
	const leafBT uint8 = 128
	var nodes [127]branchBT
	root := leafBT + order[0]
	for id, i := range order[1:] {
		p := lines[i]
		link := &root
		for *link < leafBT {
			node := &nodes[*link]
			if node.highBT(p) {
				link = &node.right
			} else {
				link = &node.left
			}
		}
		j := *link - leafBT
		q := lines[j]
		node := &nodes[id]
		if len(p) != len(q) {
			node.at = -int32((len(p) + len(q) + 1) / 2)
		} else {
			k := differenceBT(p, q)
			if k < 0 {
				first[i] = j
				continue
			}
			node.at = int32(k)
			node.pivot = uint8((int(p[k]) + int(q[k]) + 1) / 2)
		}
		node.left, node.right = *link, leafBT+i
		if !node.highBT(p) {
			node.left, node.right = node.right, node.left
		}
		*link = uint8(id)
	}
}
