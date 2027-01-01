package main

import (
	"bytes"
	"math/bits"
	"slices"
)

// Short requests usually vary in length. Keep just the earliest copy
// of each distinct line in a chain for its exact length. A crowded
// length can cost quadratic comparisons, each under 256 bytes.
func repeatAA(lines [][]byte, first *[128]uint8) {
	var head [256]uint8
	var next, large [128]uint8
	count := 0
outer:
	for i, line := range lines {
		n := len(line)
		first[i] = uint8(i)
		if n >= len(head) {
			large[count] = uint8(i)
			count++
			continue
		}
		// One-based links reserve zero for the end of the chain.
		for link := head[n]; link != 0; link = next[link-1] {
			if bytes.Equal(line, lines[link-1]) {
				first[i] = link - 1
				continue outer
			}
		}
		next[i] = head[n]
		head[n] = uint8(i + 1)
	}
	if count > 1 {
		largeRepeatsAA(lines, first, large[:count])
	}
}

// Each fork tests a single differing bit of the original data.
// Nonnegative links name first occurrences. Complemented indices name
// forks, so all 128 positions fit in either role in one signed byte.
type byteForkAA struct {
	offset int32
	shift  uint8
	child  [2]int8
}

// Long common prefixes are expensive to compare against many candidates.
// For each length, follow previously discovered differences to one leaf.
// Equal inputs always follow the same path. Only full equality permits reuse.
func largeRepeatsAA(lines [][]byte, first *[128]uint8, ids []uint8) {
	var forks [128]byteForkAA
	var roots [128]int8
	var sizes [128]int
	groups := 0
	for _, id := range ids {
		line := lines[id]
		g := slices.Index(sizes[:groups], len(line))
		if g < 0 {
			sizes[groups], roots[groups] = len(line), int8(id)
			groups++
			continue
		}
		link := &roots[g]
		for *link < 0 {
			node := &forks[^*link]
			link = &node.child[line[node.offset]>>node.shift&1]
		}
		old := lines[*link]
		pos := differenceAA(line, old)
		if pos < 0 {
			first[id] = uint8(*link)
			continue
		}
		// The packet bound of 32 MiB keeps every offset in int32.
		node := &forks[id]
		node.offset = int32(pos)
		node.shift = uint8(bits.TrailingZeros8(line[pos] ^ old[pos]))
		side := line[pos] >> node.shift & 1
		node.child[side], node.child[side^1] = int8(id), *link
		*link = ^int8(id)
	}
}

// Find any difference. Halving a known unequal span costs at most
// one additional line of byte comparisons, including a final short scan.
func differenceAA(a, b []byte) int {
	end := len(a) - 1
	if a[end] != b[end] {
		return end
	}
	if bytes.Equal(a, b) {
		return -1
	}
	lo, hi := 0, end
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
