package main

import "bytes"

// IDs are original term numbers plus one. dup chains equal literals,
// next chains distinct literals that chose the same anchor.
type termG struct {
	word                   []byte
	dup, next, offset, key uint16
}

func markG(row []uint64, terms []termG, id uint16) {
	for ; id != 0; id = terms[id].dup {
		b := id - 1
		row[b>>6] |= uint64(1) << (b & 63)
	}
}

// A repetitive file can make even the rarest available pair expensive.
// A sparse Aho-Corasick machine is built only on exhausting a comparison
// budget, with at most one state and one edge per input pattern byte.
type nodeG struct {
	fail uint32
	out  uint16
}
type machineG struct {
	edges        map[uint32]uint32
	nodes        []nodeG
	suffix, seen []uint16
}

func (m *machineG) stepG(state uint32, c byte) uint32 {
	for {
		to := m.edges[state<<8|uint32(c)]
		if to != 0 || state == 0 {
			return to
		}
		state = m.nodes[state].fail
	}
}

func buildG(terms []termG, ids []uint16, total int) *machineG {
	m := &machineG{make(map[uint32]uint32, total), make([]nodeG, 1, total+1),
		make([]uint16, len(terms)), make([]uint16, len(terms))}
	// Insert one depth at a time. Every shorter failure target,
	// including its longest terminal suffix, is already complete.
	layer := append([]uint16(nil), ids...)
	state := make([]uint32, len(terms))
	for depth := 0; len(layer) != 0; depth++ {
		next := layer[:0]
		for _, id := range layer {
			w := terms[id].word
			parent, c := state[id], w[depth]
			key := parent<<8 | uint32(c)
			to := m.edges[key]
			if to == 0 {
				var fail uint32
				if parent != 0 {
					fail = m.stepG(m.nodes[parent].fail, c)
				}
				to = uint32(len(m.nodes))
				m.edges[key] = to
				m.nodes = append(m.nodes, nodeG{fail, m.nodes[fail].out})
			}
			if depth+1 == len(w) {
				m.suffix[id] = m.nodes[to].out
				m.nodes[to].out = id
			} else {
				state[id] = to
				next = append(next, id)
			}
		}
		layer = next
	}
	return m
}

func (m *machineG) scanG(file []byte, stamp uint16, row []uint64, terms []termG) {
	var state uint32
	for _, c := range file {
		state = m.stepG(state, c)
		// A previously reported word already reported all its suffixes.
		for id := m.nodes[state].out; id != 0 && m.seen[id] != stamp; id = m.suffix[id] {
			m.seen[id] = stamp
			markG(row, terms, id)
		}
	}
}

// Exact byte or pair for short terms. Mix two adjacent pairs for
// longer terms. Every candidate is verified against the entire word.
func keyG(b []byte, q int) uint16 {
	if q == 4 {
		_ = b[3]
		v := uint32(b[0]) | uint32(b[1])<<8 | uint32(b[2])<<16 | uint32(b[3])<<24
		return uint16((v ^ (v >> 16)) * 0x9e3779b1 >> 16)
	}
	if q == 2 {
		return uint16(b[0]) | uint16(b[1])<<8
	}
	return uint16(b[0])
}

type slotG struct{ head, back uint16 }

func searchG(files [][]byte, out []uint64, stride int, terms []termG, ids []uint16, q, size int) {
	if len(ids) <= 6 {
		for _, id := range ids {
			for i, file := range files {
				if bytes.Contains(file, terms[id].word) {
					markG(out[i*stride:], terms, id)
				}
			}
		}
		return
	}
	shortest, total := 1024, 0
	for _, id := range ids {
		n := len(terms[id].word)
		shortest = min(shortest, n)
		total += n
	}
	slots := 256
	if q == 2 {
		slots = 65536
	}
	for q == 4 && slots < min(65536, 32*len(ids)) {
		slots *= 2
	}
	mask := uint16(slots - 1)
	table := make([]slotG, slots)
	counts := make([]uint16, slots)
	// At most 32768 sample positions plus one per file, then one
	// extra count per word to spread out ties. All fit in uint16.
	if total > q*len(ids) {
		hop := 1 + size/32768
		for _, f := range files {
			for i := 0; i+q <= len(f); i += hop {
				counts[keyG(f[i:], q)&mask]++
			}
		}
	}
	span := min(8, 1+(shortest-q)/2)
	for _, id := range ids {
		t := &terms[id]
		best := uint16(65535)
		for i := len(t.word) - q; i >= span-1 && best != 0; i-- {
			k := keyG(t.word[i:], q) & mask
			if counts[k] < best {
				best, t.offset, t.key = counts[k], uint16(i), k
			}
		}
		counts[t.key]++
		t.next, table[t.key].head = table[t.key].head, id
		// If an anchor could occur d positions ahead, the current
		// block is one of its predecessors and must cap the skip at d.
		for d := 1; d < span; d++ {
			k := keyG(t.word[int(t.offset)-d:], q) & mask
			table[k].back = max(table[k].back, uint16(span-d))
		}
	}
	found := make([]uint16, 0, len(ids))
	// Spend the setup allowance once. Further comparisons are bounded
	// by file length, even if the sample missed a frequent anchor.
	reserve := 8*total + 2048
	var fallback *machineG
	for i, f := range files {
		if len(f) < shortest {
			continue
		}
		row := out[i*stride:]
		found = found[:0]
		budget := reserve + 8*len(f)
	scan:
		for pos := span - 1; pos+q <= len(f); {
			cell := &table[keyG(f[pos:], q)&mask]
			for link := &cell.head; *link != 0; {
				id := *link
				t := &terms[id]
				start := pos - int(t.offset)
				end := start + len(t.word)
				budget -= 4 + len(t.word)
				if budget < 0 {
					break scan
				}
				if start >= 0 && end <= len(f) && bytes.Equal(f[start:end], t.word) {
					markG(row, terms, id)
					*link = t.next
					found = append(found, id)
					if len(found) == len(ids) {
						break scan
					}
				} else {
					link = &t.next
				}
			}
			pos += span - int(cell.back)
		}
		// Restore this document's matches to their original buckets.
		for _, id := range found {
			t := &terms[id]
			t.next, table[t.key].head = table[t.key].head, id
		}
		reserve = max(0, min(reserve, budget))
		if budget < 0 {
			if fallback == nil {
				fallback = buildG(terms, ids, total)
			}
			fallback.scanG(f, uint16(i+1), row, terms)
		}
	}
}

func matchG(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, stride*len(files))
	size, longest := 0, 0
	for _, f := range files {
		size += len(f)
		longest = max(longest, len(f))
	}
	if size == 0 || len(out) == 0 {
		return out
	}
	if len(words) <= 6 || size <= 131072/len(words) {
		for i, f := range files {
			if len(f) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(f, w) {
					out[i*stride+j/64] |= uint64(1) << uint(j&63)
				}
			}
		}
		return out
	}
	terms := make([]termG, len(words)+1)
	dict := make(map[string]uint16, len(words))
	var groups [5][]uint16
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := dict[string(w)]; first != 0 {
			terms[id].dup, terms[first].dup = terms[first].dup, id
			continue
		}
		dict[string(w)] = id
		terms[id].word = w
		q := [5]int{0, 1, 2, 2, 4}[min(4, len(w))]
		groups[q] = append(groups[q], id)
	}
	for q, ids := range groups {
		searchG(files, out, stride, terms, ids, q, size)
	}
	return out
}
