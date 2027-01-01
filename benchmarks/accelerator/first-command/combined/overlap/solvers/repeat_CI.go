package main

import "bytes"

const longCI = 512

// Varied short lengths give short chains. Distinct short lines of one
// length can require quadratic work, but each comparison is bounded.
func repeatCI(lines [][]byte, first *[128]uint8) {
	var head [256]uint8
	var next, pending [128]uint8
	count := 0
	for i, s := range lines {
		// Bucket links are indices plus one. Check the entire length.
		key := uint8(len(s))
		link := head[key]
		for link != 0 {
			old := lines[link-1]
			if len(old) == len(s) && (len(s) >= longCI || bytes.Equal(s, old)) {
				break
			}
			link = next[link-1]
		}
		if link == 0 {
			first[i] = uint8(i)
			next[i], head[key] = head[key], uint8(i+1)
		} else {
			first[i] = link - 1
			if len(s) >= longCI {
				// This is only the leader of a length group so far.
				pending[count] = uint8(i)
				count++
			}
		}
	}
	if count > 0 {
		refineCI(lines, first, pending[:count])
	}
}

type splitPointCI struct {
	at               int32 // Byte offsets fit because the packet is at most 32 MiB.
	pivot, low, high uint8
}

// Each long size gets a tree. Leaves tag the earliest index with bit 7.
// A branch uses the later index causing the split, always nonzero.
// Skew can cost many byte tests but only one candidate needs a full scan.
func refineCI(lines [][]byte, first *[128]uint8, pending []uint8) {
	var roots [128]uint8
	var tree [128]splitPointCI
	for _, i := range pending {
		s := lines[i]
		leader := first[i]
		slot := &roots[leader]
		if *slot == 0 {
			*slot = leader | 128
		}
		for *slot < 128 {
			node := &tree[*slot]
			if s[node.at] <= node.pivot {
				slot = &node.low
			} else {
				slot = &node.high
			}
		}
		j := *slot - 128
		old := lines[j]
		k := differenceCI(s, old)
		if k < 0 {
			first[i] = j
			continue
		}
		// This split keeps both leaves. Equal lines always take the same path.
		low, high := i|128, *slot
		if s[k] > old[k] {
			low, high = high, low
		}
		pivot := uint8((int(s[k]) + int(old[k])) / 2)
		tree[i] = splitPointCI{int32(k), pivot, low, high}
		*slot = i
		first[i] = i
	}
}

// Check the tail first, then bisect a known unequal span. Only full
// equality returns -1. One lookup compares at most twice its length.
func differenceCI(a, b []byte) int {
	lo, hi := len(a)-16, len(a)
	if bytes.Equal(a[lo:], b[lo:]) {
		lo, hi = 0, lo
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
