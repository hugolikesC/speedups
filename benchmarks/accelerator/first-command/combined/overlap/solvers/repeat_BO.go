package main

import (
	"bytes"
	"math/bits"
)

// A branch tests a single byte at a position where two representatives
// differed. The 32 MiB input bound keeps that position within int32.
type branchBO struct {
	offset int32
	bit    uint8
	child  [2]uint8
}

// Equal lengths are guaranteed. Look at the tail first on long lines so
// a changing final field can distinguish them without scanning the prefix.
// A negative result means the complete contents matched, including nil vs empty.
func differenceBO(a, b []byte) int {
	lo, hi := 0, len(a)
	if hi > 32 {
		tail := hi - 16
		if bytes.Equal(a[tail:], b[tail:]) {
			hi = tail
		} else {
			lo = tail
		}
	}
	if lo == 0 && bytes.Equal(a[:hi], b[:hi]) {
		return -1
	}

	// Keep a range known to differ. The lengths compared during bisection
	// sum to less than one more line, independent of the group size.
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

// Separate lengths first, then learn a decision tree per length. Only one
// representative needs an exact comparison per lookup. Distinct lengths
// 128 apart can cluster, and isolated changes can produce a skewed tree.
func repeatBO(lines [][]byte, first *[128]uint8) {
	if len(lines) == 1 {
		first[0] = 0
		return
	}
	var owner, root [128]uint8
	var branches [128]branchBO
	for i, line := range lines {
		id := uint8(i)
		first[i] = id
		slot := len(line) & 127
		// Store the first owner plus one. Before each insertion at most
		// 127 slots can be occupied. Resolve collisions by exact length.
		for owner[slot] != 0 && len(lines[owner[slot]-1]) != len(line) {
			slot = (slot + 1) & 127
		}
		if owner[slot] == 0 {
			owner[slot] = id + 1
			root[slot] = id
			continue
		}

		// References below 128 name the earliest occurrence of a value.
		// The high bit selects a branch created on that insertion.
		link := &root[slot]
		for *link >= 128 {
			node := &branches[*link-128]
			link = &node.child[(line[node.offset]>>node.bit)&1]
		}
		prev := *link
		old := lines[prev]
		at := differenceBO(line, old)
		if at < 0 {
			first[i] = prev
			continue
		}

		// Split only this leaf. Equal inputs follow identical decisions,
		// and the old representative stays reachable on its own side.
		node := &branches[i]
		node.offset = int32(at)
		node.bit = uint8(bits.TrailingZeros8(line[at] ^ old[at]))
		side := (line[at] >> node.bit) & 1
		node.child[side] = id
		node.child[side^1] = prev
		*link = id | 128
	}
}
