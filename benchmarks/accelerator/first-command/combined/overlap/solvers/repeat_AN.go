package main

import "bytes"

// A fork separates two actual lines by a byte comparison. A missing byte
// goes left, so a zero threshold separates a shorter line from a longer one.
type forkAN struct {
	at               uint32
	cut, left, right uint8
}

// Unequal, equal-length lines have at least one differing byte. Prefer
// the tail for reports with shared headers. Halving skips long equal spans.
func differentAN(a, b []byte) int {
	end := len(a)
	if a[end-1] != b[end-1] {
		return end - 1
	}
	if a[0] != b[0] {
		return 0
	}
	lo := 0
	for end-lo > 32 {
		mid := (lo + end) / 2
		if a[mid] != b[mid] {
			return mid
		}
		if bytes.Equal(a[mid+1:end], b[mid+1:end]) {
			end = mid
		} else {
			lo = mid + 1
		}
	}
	for a[end-1] == b[end-1] {
		end--
	}
	return end - 1
}

// repeatAN groups by length modulo 256. Common lengths lead to small
// decision trees so even long shared prefixes need only one equality test
// at a leaf. Sorted arrivals can produce unbalanced trees, with at most
// 127 byte decisions per line. Repeated lines never create another leaf.
func repeatAN(lines [][]byte, first *[128]uint8) {
	if len(lines) == 1 {
		first[0] = 0
		return
	}
	// Zero means empty. Leaves 1..128 store index+1. A new fork uses
	// 128+i, always in 129..255 because the first line needs no fork.
	var roots [256]uint8
	var forks [128]forkAN
	for i, line := range lines {
		edge := &roots[uint8(len(line))]
		for *edge > 128 {
			f := &forks[*edge-128]
			edge = &f.left
			if int(f.at) < len(line) && line[f.at] >= f.cut {
				edge = &f.right
			}
		}
		if *edge == 0 {
			first[i] = uint8(i)
			*edge = uint8(i + 1)
			continue
		}
		j := *edge - 1
		prev := lines[j]
		if bytes.Equal(prev, line) {
			first[i] = j
			continue
		}

		// Split only the reached leaf. All copies of either line will
		// follow its earlier decisions and now also take its new branch.
		at := min(len(prev), len(line))
		var cut uint8
		if len(prev) == len(line) {
			at = differentAN(prev, line)
			cut = uint8((uint16(prev[at]) + uint16(line[at]) + 1) / 2)
		}
		left, right := *edge, uint8(i+1)
		if at < len(prev) && prev[at] >= cut {
			left, right = right, left
		}
		forks[i] = forkAN{uint32(at), cut, left, right}
		*edge = uint8(128 + i)
		first[i] = uint8(i)
	}
}
