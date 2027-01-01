package main

import "bytes"

// Short reports usually differ in length. Each chain holds only the first
// copy of each value, with one-based links so that zero ends the chain.
// Many distinct short reports of the same length can take quadratic work.
func repeatD(lines [][]byte, first *[128]uint8) {
	var heads, next, large [128]uint8
	count := 0
outer:
	for i, line := range lines {
		if len(line) >= 512 {
			large[count] = uint8(i)
			count++
			continue
		}
		slot := len(line) % len(heads)
		for ref := heads[slot]; ref != 0; ref = next[ref-1] {
			if bytes.Equal(line, lines[ref-1]) {
				first[i] = ref - 1
				continue outer
			}
		}
		first[i] = uint8(i)
		next[i], heads[slot] = heads[slot], uint8(i+1)
	}
	if count != 0 {
		first[large[0]] = large[0]
		if count > 1 {
			largeD(lines, large[:count], first)
		}
	}
}

// A branch tests length and optionally a byte known to separate two
// distinct lines. Links use +(index+1) for branches and -(index+1) for leaves.
type branchD struct {
	at          int32
	same, other int16
}

// Equal inputs make the same decisions. Only split leaves, so a new copy
// always reaches its earliest representative. Even a skewed tree needs
// at most 127 cheap decisions and one full equality check per long line.
func largeD(lines [][]byte, ids []uint8, first *[128]uint8) {
	var tree [128]branchD
	root := -int16(ids[0]) - 1
	for _, i := range ids[1:] {
		line := lines[i]
		link := &root
		for *link > 0 {
			k := *link - 1
			node := &tree[k]
			pivot := lines[k]
			if len(line) == len(pivot) && (node.at < 0 || line[node.at] == pivot[node.at]) {
				link = &node.same
			} else {
				link = &node.other
			}
		}

		j := uint8(-*link - 1)
		previous := lines[j]
		at := -1
		if len(line) == len(previous) {
			at = len(line) - 1
			if line[at] == previous[at] {
				if bytes.Equal(line, previous) {
					first[i] = j
					continue
				}
				at = differenceD(line, previous)
			}
		}
		// The new line follows same. The previous one necessarily follows other.
		id := int16(i) + 1
		tree[i] = branchD{int32(at), -id, *link}
		*link = id
		first[i] = i
	}
}

// An unequal range has at least one unequal half. Finding a separating
// byte costs at most one extra line scan, even with long common prefixes.
func differenceD(a, b []byte) int {
	lo, hi := 0, len(a)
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
