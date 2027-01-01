package main

import "bytes"

// Short reports usually differ in length. Chains hold only first occurrences,
// with one-based links so the zero value is an empty bucket. Many distinct
// short rows of equal length can take quadratic work, bounded at 8128 checks.
func repeatCJ(lines [][]byte, first *[128]uint8) {
	var head [256]uint8
	var next, ordered [128]uint8
	used := 0

rows:
	for i, row := range lines {
		n := len(row)
		if n < len(head) {
			for link := head[n]; link != 0; link = next[link-1] {
				if bytes.Equal(row, lines[link-1]) {
					first[i] = link - 1
					continue rows
				}
			}
			first[i] = uint8(i)
			next[i] = head[n]
			head[n] = uint8(i + 1)
			continue
		}

		// Keep large rows in a sorted directory. Only indices move.
		lo, hi := 0, used
		for lo < hi {
			mid := (lo + hi) / 2
			j := ordered[mid]
			order := compareLargeCJ(row, lines[j])
			if order < 0 {
				hi = mid
			} else if order > 0 {
				lo = mid + 1
			} else {
				first[i] = j
				continue rows
			}
		}
		copy(ordered[lo+1:used+1], ordered[lo:used])
		ordered[lo] = uint8(i)
		used++
		first[i] = uint8(i)
	}
}

// Compare length, header, then disjoint blocks growing from the end.
// This fixed ordering finds changes near either end cheaply, even with
// long shared prefixes. Differences deep in the middle can still cost a
// full read per comparison. Equal rows always compare every byte.
func compareLargeCJ(a, b []byte) int {
	end := len(a)
	if end != len(b) {
		return end - len(b)
	}
	if c := bytes.Compare(a[:16], b[:16]); c != 0 {
		return c
	}
	for size := 32; end > 16; size *= 2 {
		start := max(16, end-size)
		if c := bytes.Compare(a[start:end], b[start:end]); c != 0 {
			return c
		}
		end = start
	}
	return 0
}
