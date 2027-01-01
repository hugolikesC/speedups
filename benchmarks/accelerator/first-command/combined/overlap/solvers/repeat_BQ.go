package main

import "bytes"

// Short lines of varied lengths usually need just one lookup. Chains
// contain only distinct short lines and the first long line of each length.
// Many different short lines of one length can require quadratic comparisons.
func repeatBQ(lines [][]byte, first *[128]uint8) {
	var heads [256]uint8
	var next, pending [128]uint8
	count := 0
outer:
	for i, line := range lines {
		// Links store index plus one so zero means end of chain.
		slot := uint8(len(line))
		for link := heads[slot]; link != 0; link = next[link-1] {
			j := link - 1
			if len(line) != len(lines[j]) {
				continue
			}
			if len(line) >= 256 {
				// Record the length group until we resolve its contents.
				pending[count] = uint8(i)
				count++
			} else if !bytes.Equal(line, lines[j]) {
				continue
			}
			first[i] = j
			continue outer
		}
		first[i] = uint8(i)
		next[i] = heads[slot]
		heads[slot] = uint8(i) + 1
	}
	if count == 1 {
		i := pending[0]
		if !bytes.Equal(lines[i], lines[first[i]]) {
			first[i] = i
		}
	} else if count > 1 {
		resolveBQ(lines, first, pending[:count])
	}
}

type forkBQ struct {
	at             uint32
	cut, low, high uint8
}

// For each repeated long length, route to one earlier representative.
// A split tests a byte known to differ, so equal lines always take the
// same branch. Only a full comparison can confirm a match. This avoids
// rescanning a long shared prefix against every distinct predecessor.
// A skewed tree can still take one byte comparison per prior distinct line.
func resolveBQ(lines [][]byte, first *[128]uint8, pending []uint8) {
	var roots, last [128]uint8
	var forks [128]forkBQ
	for _, i := range pending {
		group := first[i]
		roots[group], last[group] = group, i
	}
	for _, i := range pending {
		group := first[i]
		line := lines[i]
		link := &roots[group]
		// Leaves are original indices. The high bit marks internal nodes.
		for *link >= 128 {
			f := &forks[*link-128]
			if line[f.at] < f.cut {
				link = &f.low
			} else {
				link = &f.high
			}
		}
		j := *link
		old := lines[j]
		if bytes.Equal(line, old) {
			first[i] = j
			continue
		}
		first[i] = i
		if i == last[group] {
			continue
		}

		// Narrow a known unequal interval by comparing its left half.
		lo, hi := 0, len(line)
		for hi-lo > 16 && line[lo] == old[lo] {
			mid := (lo + hi) / 2
			if bytes.Equal(line[lo:mid], old[lo:mid]) {
				lo = mid
			} else {
				hi = mid
			}
		}
		for line[lo] == old[lo] {
			lo++
		}
		left, right := i, j
		if line[lo] > old[lo] {
			left, right = j, i
		}
		cut := (int(line[lo]) + int(old[lo]) + 1) / 2
		forks[i] = forkBQ{uint32(lo), uint8(cut), left, right}
		*link = i | 128
	}
}
