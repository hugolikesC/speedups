package main

import "bytes"

const shortBP = 256

// Short lines usually differ in length. Link only distinct representatives
// of each exact length, using index+1 so that zero ends a chain. Many unique
// short lines of one length can still require quadratic comparisons.
func repeatBP(lines [][]byte, first *[128]uint8) {
	var head [shortBP]uint8
	var next [128]uint8
	start := len(lines)
recordsBP:
	for i, b := range lines {
		n := len(b)
		if n >= shortBP {
			if i < start {
				start = i
			}
			continue
		}
		for p := head[n]; p != 0; p = next[p-1] {
			if bytes.Equal(b, lines[p-1]) {
				first[i] = p - 1
				continue recordsBP
			}
		}
		first[i] = uint8(i)
		next[i], head[n] = head[n], uint8(i+1)
	}
	if start < len(lines) {
		longBP(lines, first, start)
	}
}

type splitBP struct {
	at        uint32
	pivot     byte
	low, high uint8
}

// A separate decision tree per long length avoids rescanning a shared
// prefix against many representatives. Only a complete equality check at
// a leaf permits reuse. Ordered byte changes can produce a skewed tree.
func longBP(lines [][]byte, first *[128]uint8, start int) {
	var heads, next, roots [128]uint8
	var splits [128]splitBP
	for i := start; i < len(lines); i++ {
		b := lines[i]
		if len(b) < shortBP {
			continue
		}
		first[i] = uint8(i)
		slot := len(b) & 127
		p := heads[slot]
		for p != 0 && len(lines[p-1]) != len(b) {
			p = next[p-1]
		}
		if p == 0 {
			next[i], heads[slot] = heads[slot], uint8(i+1)
			roots[i] = uint8(i)
			continue
		}

		// The high bit distinguishes a split from a leaf's original index.
		link := &roots[p-1]
		for *link >= 128 {
			node := &splits[*link-128]
			if b[node.at] <= node.pivot {
				link = &node.low
			} else {
				link = &node.high
			}
		}
		old := lines[*link]
		at := len(b) - 1
		if b[at] == old[at] {
			if bytes.Equal(b, old) {
				first[i] = *link
				continue
			}
			// The remaining interval always contains a differing byte.
			lo, hi := 0, at
			for hi-lo > 16 {
				mid := (lo + hi) / 2
				if bytes.Equal(b[lo:mid], old[lo:mid]) {
					lo = mid
				} else {
					hi = mid
				}
			}
			at = lo
			for b[at] == old[at] {
				at++
			}
		}
		low, high := *link, uint8(i)
		if b[at] < old[at] {
			low, high = high, low
		}
		pivot := byte((int(b[at]) + int(old[at])) / 2)
		splits[i] = splitBP{uint32(at), pivot, low, high}
		*link = 128 + uint8(i)
	}
}
