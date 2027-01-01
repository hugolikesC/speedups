package main

import "bytes"

// Short rows share a list by length. Long rows also split on actual bytes
// that separated previous rows. This avoids rescanning a long common prefix
// against every representative. Skewed splits can cost many single probes.
type branchBU struct {
	at        int32
	want      byte
	hit, miss uint8
}

// Equal nonzero lengths. Return a differing position, or -1 for an exact match.
// Try the tail before reading a possibly long shared beginning. After a
// mismatch, keep a half known to differ, then search at most 32 bytes.
func differenceBU(a, b []byte) int {
	lo, hi := 0, len(a)
	if a[hi-1] != b[hi-1] {
		return hi - 1
	}
	if bytes.Equal(a, b) {
		return -1
	}
	if a[0] != b[0] {
		return 0
	}
	for hi-lo > 32 {
		mid := (lo + hi) / 2
		if bytes.Equal(a[mid:hi], b[mid:hi]) {
			hi = mid
		} else {
			lo = mid
		}
	}
	for a[lo] == b[lo] {
		lo++
	}
	return lo
}

func repeatBU(lines [][]byte, first *[128]uint8) {
	// Zero is empty. Codes 1..128 name the earliest representative plus
	// one. Code 128+i names the split introduced by row i, necessarily i>0.
	var heads [256]uint8
	var nodes [128]branchBU
rows:
	for i, row := range lines {
		n := len(row)
		id := uint8(i + 1)
		if n < 128 {
			for p := heads[n]; p != 0; p = nodes[p-1].miss {
				if bytes.Equal(row, lines[p-1]) {
					first[i] = p - 1
					continue rows
				}
			}
			nodes[i].miss = heads[n]
			heads[n] = id
			first[i] = uint8(i)
			continue
		}

		link := &heads[128+(n&127)]
		for *link > 128 {
			node := &nodes[*link-128]
			k := int(node.at)
			// A negative position represents a length comparison.
			if (k < 0 && n == -k) || (k >= 0 && k < n && row[k] == node.want) {
				link = &node.hit
			} else {
				link = &node.miss
			}
		}
		if *link == 0 {
			*link = id
		} else {
			other := lines[*link-1]
			split := branchBU{at: int32(-n), hit: id, miss: *link}
			if len(other) == n {
				k := differenceBU(row, other)
				if k < 0 {
					first[i] = *link - 1
					continue
				}
				split.at, split.want = int32(k), row[k]
			}
			// Replace only this leaf. The test separates its old row
			// from the new one, and equal future rows follow the same path.
			nodes[i] = split
			*link = 128 + uint8(i)
		}
		first[i] = uint8(i)
	}
}
