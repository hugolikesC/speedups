package main

import "bytes"

const longBW = 256

// Short records of varied lengths need few comparisons. Many distinct
// short records of one size can still take quadratic work. All links use
// index + 1, leaving zero for the end of a chain.
func repeatBW(lines [][]byte, first *[128]uint8) {
	var heads, next [128]uint8
	start := len(lines)
rows:
	for i, line := range lines {
		slot := len(line) % len(heads)
		for link := heads[slot]; link != 0; link = next[link-1] {
			j := link - 1
			if len(lines[j]) != len(line) {
				continue
			}
			if len(line) >= longBW {
				// Store the first of this length as a provisional root.
				start = min(start, i)
			} else if !bytes.Equal(line, lines[j]) {
				continue
			}
			first[i] = j
			continue rows
		}
		first[i] = uint8(i)
		next[i] = heads[slot]
		heads[slot] = uint8(i + 1)
	}
	if start < len(lines) {
		resolveBW(lines, first, start)
	}
}

// Build the trees only when long records share a length. A line follows
// byte tests to one representative. Appending a test after the failed
// ones preserves all earlier routes. The test distinguishes the new line
// from the representative, so both will reach their own nodes on repeats.
func resolveBW(lines [][]byte, first *[128]uint8, start int) {
	var child, sibling [128]uint8
	var at [128]uint32
	for i := start; i < len(lines); i++ {
		line, j := lines[i], first[i]
		if int(j) == i || len(line) < longBW {
			continue
		}
		link := &child[j]
		for *link != 0 {
			k := *link - 1
			pos := at[k]
			if line[pos] == lines[k][pos] {
				j = k
				link = &child[k]
			} else {
				link = &sibling[k]
			}
		}
		pos := differenceBW(line, lines[j])
		if pos < 0 {
			first[i] = j
			continue
		}
		at[i] = uint32(pos)
		*link = uint8(i + 1)
		first[i] = uint8(i)
	}
}

// For long common prefixes try the tail first. Equality requires both
// spans. Bisect a known unequal span to find one differing byte. Even a
// skewed tree needs only one such comparison per incoming line.
func differenceBW(a, b []byte) int {
	lo, hi := len(a)-64, len(a)
	if bytes.Equal(a[lo:], b[lo:]) {
		hi, lo = lo, 0
		if bytes.Equal(a[:hi], b[:hi]) {
			return -1
		}
	}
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
