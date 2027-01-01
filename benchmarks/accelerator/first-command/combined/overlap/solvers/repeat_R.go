package main

import "bytes"

// Each split separates two equal-length representatives by one actual byte.
// A matching path is only a candidate. Always compare the full line at a leaf.
type splitR struct {
	pos       uint32
	pivot     byte
	low, high uint8
}

// For equal lengths above 256, return a differing position, or -1 for equality.
// Search for a split inside just one failed block, even after a huge common prefix.
func differenceR(a, b []byte) int {
	last := len(a) - 1
	if a[last] != b[last] {
		return last
	}
	for lo := 0; lo < len(a); {
		hi := min(lo+4096, len(a))
		if bytes.Equal(a[lo:hi], b[lo:hi]) {
			lo = hi
			continue
		}
		// [lo, hi) contains at least one difference.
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
	return -1
}

// Length buckets keep short mixed packets cheap. Short distinct lines of
// equal length can take quadratic comparisons. Long lines use a decision
// tree per length to avoid comparing a shared prefix with many candidates.
// Bad splits can still give a deep tree, but each decision reads one byte.
func repeatR(lines [][]byte, first *[128]uint8) {
	var head [256]uint8
	var next, root [128]uint8
	var tree [128]splitR
lineLoop:
	for i, line := range lines {
		id := uint8(i)
		first[i] = id
		bucket := uint8(len(line))
		// Bucket links store an index plus one, with zero for the end.
		for h := head[bucket]; h != 0; h = next[h-1] {
			j := h - 1
			if len(lines[j]) != len(line) {
				continue
			}
			if len(line) <= 256 {
				if bytes.Equal(lines[j], line) {
					first[i] = j
					continue lineLoop
				}
				continue
			}

			// Tree links 0..127 are leaves, 128..255 are split indices plus 128.
			link := &root[j]
			for *link >= 128 {
				cut := &tree[*link-128]
				if line[cut.pos] < cut.pivot {
					link = &cut.low
				} else {
					link = &cut.high
				}
			}
			old := *link
			pos := differenceR(line, lines[old])
			if pos < 0 {
				first[i] = old
			} else {
				// Replace only this leaf. Both representatives keep their indices.
				if line[pos] < lines[old][pos] {
					tree[i] = splitR{uint32(pos), lines[old][pos], id, old}
				} else {
					tree[i] = splitR{uint32(pos), line[pos], old, id}
				}
				*link = 128 + id
			}
			continue lineLoop
		}
		next[i] = head[bucket]
		head[bucket] = id + 1
		root[i] = id
	}
}
