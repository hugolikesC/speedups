package main

import "bytes"

// A branch tests one position where two lines of the same length differ.
// Child values below 128 name original lines. The high bit marks branches.
type branchV struct {
	pos                uint32
	value, same, other uint8
}

// The two slices have equal length and differ somewhere. Prefer an edit
// near the end so long common beginnings need no second complete scan.
func differenceV(a, b []byte) int {
	lo, hi := 0, len(a)
	if a[hi-1] != b[hi-1] {
		return hi - 1
	}
	if a[0] != b[0] {
		return 0
	}
	for hi-lo > 16 {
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

// A new line follows the same branches as any earlier equal line.
// Split only on a verified difference, keeping the original leaf intact.
func insertV(lines [][]byte, i uint8, link *uint8, tree *[128]branchV) uint8 {
	row := lines[i]
	for *link >= 128 {
		branch := &tree[*link-128]
		if row[branch.pos] == branch.value {
			link = &branch.same
		} else {
			link = &branch.other
		}
	}
	j := *link
	if bytes.Equal(row, lines[j]) {
		return j
	}
	pos := differenceV(row, lines[j])
	tree[i] = branchV{uint32(pos), row[pos], i, j}
	*link = i | 128
	return i
}

func repeatV(lines [][]byte, first *[128]uint8) {
	if len(lines) == 1 {
		first[0] = 0
		return
	}
	// Short requests often differ in length. Use one-based links with
	// zero as the end marker. Only distinct lines enter the index.
	var head, next, root [128]uint8
	var tree [128]branchV
rows:
	for i, row := range lines {
		slot := len(row) % len(head)
		for id := head[slot]; id != 0; id = next[id-1] {
			j := id - 1
			if len(lines[j]) != len(row) {
				continue
			}
			// Each length above 256 bytes has one tree. Many distinct short
			// rows of one size or a skewed tree can require O(n²) probes.
			if len(row) > 256 {
				first[i] = insertV(lines, uint8(i), &root[j], &tree)
				continue rows
			}
			if bytes.Equal(row, lines[j]) {
				first[i] = j
				continue rows
			}
		}
		first[i] = uint8(i)
		next[i] = head[slot]
		head[slot] = uint8(i + 1)
		root[i] = uint8(i)
	}
}
