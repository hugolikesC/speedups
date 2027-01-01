package main

import "bytes"

// For equal lengths, return any differing byte or -1 for exact equality.
// Compare from the end in blocks so a long shared header often goes
// unread. Only one unequal block ever needs a search for a split.
func differenceAS(a, b []byte) int {
	// Equal lengths and the same starting byte address imply identical
	// read-only spans. Avoid walking many blocks for such aliases.
	if len(a) > 2048 && &a[0] == &b[0] {
		return -1
	}
	for end := len(a); end > 0; {
		start := max(0, end-2048)
		if bytes.Equal(a[start:end], b[start:end]) {
			end = start
			continue
		}
		if a[end-1] != b[end-1] {
			return end - 1
		}
		if a[start] != b[start] {
			return start
		}
		// Retain an interval known to contain at least one difference.
		for end-start > 24 {
			mid := (start + end) / 2
			if a[mid] != b[mid] {
				return mid
			}
			if bytes.Equal(a[start:mid], b[start:mid]) {
				start = mid + 1
			} else {
				end = mid
			}
		}
		for a[start] == b[start] {
			start++
		}
		return start
	}
	return -1
}

// A short line that ends before the test byte takes the low branch.
// A threshold of zero therefore separates two different lengths.
type forkAS struct {
	offset               uint32
	threshold, low, high byte
}

// Short packets with varied lengths usually reach a leaf immediately.
// Repeated lengths cost at most one candidate comparison per line.
// Ordered changes at successive offsets can produce an unbalanced tree.
func repeatAS(lines [][]byte, first *[128]uint8) {
	// Zero means empty. Leaves 1..128 store the first index plus one.
	// Fork 128+i was created on arrival i, which must be at least 1.
	var roots [256]byte
	var forks [128]forkAS
	for i, line := range lines {
		// Group by the low byte of length. Check the full length at
		// the leaf, even when there have been no earlier splits.
		edge := &roots[byte(len(line))]
		for *edge > 128 {
			test := &forks[*edge-128]
			if int(test.offset) >= len(line) || line[test.offset] < test.threshold {
				edge = &test.low
			} else {
				edge = &test.high
			}
		}
		if *edge == 0 {
			*edge = byte(i + 1)
			first[i] = byte(i)
			continue
		}

		// Equal lines always take the same branches. Split only at a
		// proven difference, leaving the original representative intact.
		old := lines[*edge-1]
		offset := min(len(old), len(line))
		threshold := byte(0)
		lower := len(line) < len(old)
		if len(old) == len(line) {
			offset = differenceAS(line, old)
			if offset < 0 {
				first[i] = *edge - 1
				continue
			}
			a, b := line[offset], old[offset]
			threshold = byte((int(a) + int(b) + 1) / 2)
			lower = a < b
		}
		low, high := *edge, byte(i+1)
		if lower {
			low, high = high, low
		}
		forks[i] = forkAS{uint32(offset), threshold, low, high}
		*edge = byte(128 + i)
		first[i] = byte(i)
	}
}
