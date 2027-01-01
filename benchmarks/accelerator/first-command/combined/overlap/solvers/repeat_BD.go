package main

import "bytes"

const shortBD = 256

// Short lines usually have varied lengths. Keep a chain of distinct
// representatives per exact length, using index plus one so zero means
// empty. Many different short lines of one length can cost quadratic work.
func repeatBD(lines [][]byte, first *[128]uint8) {
	var head [shortBD]uint8
	var next [128]uint8
	long := false
	for i, line := range lines {
		n := len(line)
		if n >= shortBD {
			long = true
			continue
		}
		id := head[n]
		for id != 0 && !bytes.Equal(lines[id-1], line) {
			id = next[id-1]
		}
		if id == 0 {
			id = uint8(i + 1)
			next[i], head[n] = head[n], id
		}
		first[i] = id - 1
	}
	if long {
		longBD(lines, first)
	}
}

// The long path uses a decision tree to avoid comparing a common prefix
// with every previous line. A positive link is an index plus one. A
// negative link names a split created on inserting the corresponding line.
// Many distinct values at one position can make this tree unbalanced.
type forkBD struct {
	at          int32
	same, other int16
}

func longBD(lines [][]byte, first *[128]uint8) {
	var roots [128]int16
	var forks [128]forkBD
	for i, line := range lines {
		n := len(line)
		if n < shortBD {
			continue
		}
		link := &roots[n%len(roots)]
		for *link < 0 {
			j := -*link
			node := &forks[j]
			pivot := lines[j]
			if n == len(pivot) && (node.at < 0 || line[node.at] == pivot[node.at]) {
				link = &node.same
			} else {
				link = &node.other
			}
		}
		id := int16(i + 1)
		if *link == 0 {
			*link = id
		} else {
			j := *link - 1
			prior := lines[j]
			at := int32(-1) // Different lengths alone distinguish these lines.
			if len(prior) == n {
				at = int32(n - 1)
				if line[at] == prior[at] {
					if bytes.Equal(line, prior) {
						first[i] = uint8(j)
						continue
					}
					at = differenceBD(line, prior)
				}
			}
			// Equal lines follow identical decisions. Split this leaf only
			// after proving inequality. No earlier representative moves.
			forks[i] = forkBD{at, id, *link}
			*link = -int16(i)
		}
		first[i] = uint8(i)
	}
}

// Locate a differing byte in two unequal lines of equal length.
// Halving keeps the total length of the tested spans below one line.
func differenceBD(a, b []byte) int32 {
	if a[0] != b[0] {
		return 0
	}
	lo, hi := 0, len(a)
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
	return int32(lo)
}
