package main

import "bytes"

// The first disagreement splits a group of equal-length lines.
// This function is called only for unequal long lines. Halving
// the remaining search interval compares at most one more line.
func mismatchAM(a, b []byte) uint32 {
	lo, hi := 0, len(a)
	for hi-lo > 1 {
		mid := (lo + hi) / 2
		if bytes.Equal(a[lo:mid], b[lo:mid]) {
			lo = mid
		} else {
			hi = mid
		}
	}
	return uint32(lo)
}

// A new distinct line supplies one fork. The old candidate stays on
// the equal branch. The new line represents the other branch.
type forkAM struct {
	at          uint32
	same, other uint8
}

func repeatAM(lines [][]byte, first *[128]uint8) {
	if len(lines) == 1 {
		first[0] = 0
		return
	}

	// Link distinct short lines and just one root per long length.
	// Bucket links use index plus one, with zero denoting the end.
	var head [256]uint8
	var next [128]uint8
	var forks [128]forkAM
outer:
	for i, line := range lines {
		key := uint8(len(line))
		for ref := head[key]; ref != 0; ref = next[ref-1] {
			j := ref - 1
			if len(line) != len(lines[j]) {
				continue
			}
			// Short, varied requests usually need few comparisons.
			// A large number of short lines of one size can cost quadratic work.
			if len(line) < 256 {
				if bytes.Equal(line, lines[j]) {
					first[i] = j
					continue outer
				}
				continue
			}

			// Learned split positions avoid repeatedly scanning shared
			// prefixes. Fork links use raw indices since every fork
			// belongs to a later line and therefore has a nonzero index.
			link := &forks[j].other
			for *link != 0 {
				child := *link
				at := forks[child].at
				if line[at] == lines[j][at] {
					link = &forks[child].same
				} else {
					j = child
					link = &forks[child].other
				}
			}
			if bytes.Equal(line, lines[j]) {
				first[i] = j
			} else {
				forks[i].at = mismatchAM(line, lines[j])
				*link = uint8(i)
				first[i] = uint8(i)
			}
			continue outer
		}
		first[i] = uint8(i)
		next[i] = head[key]
		head[key] = uint8(i + 1)
	}
}
