package main

import "bytes"

// Short, varied lengths usually need only a direct table lookup. Only first
// occurrences enter a chain. Distinct short rows of one length can still
// require quadratically many comparisons, each of at most 255 bytes.
func repeatBY(lines [][]byte, first *[128]uint8) {
	var heads [256]uint8
	var next, long [128]uint8
	count := 0
rows:
	for i, row := range lines {
		id := uint8(i)
		first[i] = id
		n := len(row)
		if n >= len(heads) {
			long[count] = id
			count++
			continue
		}
		// Chain links store position plus one so zero means empty.
		for link := heads[n]; link != 0; link = next[link-1] {
			if bytes.Equal(row, lines[link-1]) {
				first[i] = link - 1
				continue rows
			}
		}
		next[i] = heads[n]
		heads[n] = id + 1
	}
	if count > 1 {
		longBY(lines, long[:count], first)
	}
}

// A branch asks one exact byte question at a known difference. Leaves are
// row indices. A set high bit identifies a branch by the row that created it.
type branchBY struct {
	at             uint32
	value, yes, no uint8
}

func longBY(lines [][]byte, ids []uint8, first *[128]uint8) {
	var head, next, root [128]uint8
	var branches [128]branchBY
	for _, id := range ids {
		row := lines[id]
		slot := &head[len(row)%len(head)]
		for *slot != 0 && len(lines[*slot-1]) != len(row) {
			slot = &next[*slot-1]
		}
		if *slot == 0 {
			*slot = id + 1
			root[id] = id
			continue
		}
		// Equal rows always take the same path. Even an unbalanced tree
		// needs just one full candidate comparison after the byte tests.
		link := &root[*slot-1]
		for *link >= 128 {
			b := &branches[*link-128]
			if row[b.at] == b.value {
				link = &b.yes
			} else {
				link = &b.no
			}
		}
		old := *link
		at := differenceBY(row, lines[old])
		if at < 0 {
			first[id] = old
			continue
		}
		branches[id] = branchBY{uint32(at), row[at], id, old}
		*link = 128 | id
	}
}

// Long rows often share a header. A changed tail gives a split immediately.
// Otherwise halve a known unequal interval until a short scan suffices.
func differenceBY(a, b []byte) int {
	hi := len(a) - 1
	if a[hi] != b[hi] {
		return hi
	}
	if a[0] != b[0] {
		return 0
	}
	if bytes.Equal(a, b) {
		return -1
	}
	lo := 1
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
