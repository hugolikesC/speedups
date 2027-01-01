package main

import "bytes"

// Each fork tests one actual byte that separated two different lines.
// All lines below a fork have the same length, at most 32 MiB.
type forkBH struct {
	at               int32
	limit, low, high uint8
}

// Find a differing position in equal-length lines, or -1 on an exact hit.
// Short changes at either end are cheap. For a long shared prefix the
// half-range comparisons inspect less than another full line in total.
func differenceBH(a, b []byte) int {
	if len(a) == 0 {
		return -1
	}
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
	// At least one byte differs in [lo, hi).
	lo, hi := 1, last
	for hi-lo > 12 {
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

// Grouping by length favors short packets with varied sizes. Within a
// group, even a long common prefix requires only one full equality test
// per arrival. Ordered differences can produce a skewed tree, and lengths
// spaced 128 bytes apart can make long chains of length checks.
func repeatBH(lines [][]byte, first *[128]uint8) {
	if len(lines) == 1 {
		first[0] = 0
		return
	}
	var head, next, root [128]uint8
	var forks [128]forkBH
	for i, line := range lines {
		first[i] = uint8(i)
		// Length chains use one-based positions so zero means absent.
		slot := len(line) % len(head)
		g := head[slot]
		for g != 0 && len(lines[g-1]) != len(line) {
			g = next[g-1]
		}
		if g == 0 {
			next[i] = head[slot]
			head[slot] = uint8(i + 1)
			root[i] = uint8(i)
			continue
		}

		// Leaves are first positions 0..127. A new distinct line i can
		// create at most one fork, numbered 128+i.
		link := &root[g-1]
		for *link >= 128 {
			f := &forks[*link-128]
			if line[f.at] <= f.limit {
				link = &f.low
			} else {
				link = &f.high
			}
		}
		old := lines[*link]
		at := differenceBH(line, old)
		if at < 0 {
			first[i] = *link
			continue
		}
		// Split only this leaf. Equal arrivals follow the same decisions
		// and never replace the original representative.
		f := &forks[i]
		f.at = int32(at)
		f.limit = uint8((int(line[at]) + int(old[at])) / 2)
		f.low, f.high = *link, uint8(i)
		if line[at] < old[at] {
			f.low, f.high = f.high, f.low
		}
		*link = uint8(128 + i)
	}
}
