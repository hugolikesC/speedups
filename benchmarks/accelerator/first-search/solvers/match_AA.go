package main

import "bytes"

// Links use one-based word numbers so zero can end either list.
type linkAA struct {
	triple                       uint32
	next, duplicate, offset, key uint16
	file                         uint16
	misses                       uint8
}

type bucketAA struct {
	head       uint16
	back, cost uint8
}

type indexAA struct {
	words          [][]byte
	links          []linkAA
	table          []bucketAA
	removed        []uint16
	jump, shortest int
}

func tripleAA(b []byte, i int) uint32 {
	return uint32(b[i])<<16 | uint32(b[i+1])<<8 | uint32(b[i+2])
}

func keyAA(v uint32, mask uint16) uint16 {
	return uint16((v*0x9e3779b1)>>16) & mask
}

func (s *indexAA) buildAA(files [][]byte, total int, ids []int) {
	size := 4096
	for size < 16*len(ids) {
		size *= 2
	}
	s.table = make([]bucketAA, size)
	s.removed = make([]uint16, len(ids))
	mask := uint16(size - 1)
	s.shortest = len(s.words[ids[0]])
	for _, j := range ids {
		s.shortest = min(s.shortest, len(s.words[j]))
	}
	// Sample the input sparsely. Costs influence choice, never correctness.
	pace := max(17, (total>>14)|1)
	for _, f := range files {
		if len(f) < s.shortest {
			continue
		}
		for i := 0; i+2 < len(f); i += pace {
			b := &s.table[keyAA(tripleAA(f, i), mask)]
			if b.cost < 255 {
				b.cost++
			}
		}
	}
	// Reserve some bytes before each anchor for skipping, leaving the
	// rest for choosing a rare triple even among words of similar length.
	s.jump = min(16, (s.shortest-1)*2/3)
	for _, j := range ids {
		w := s.words[j]
		best, off := 256, 0
		for i := len(w) - 3; i >= 0; i-- {
			// Look closer to the start only to escape a hot suffix.
			if i < s.jump-1 && best < 8 {
				break
			}
			cost := int(s.table[keyAA(tripleAA(w, i), mask)].cost)
			if cost < best {
				best, off = cost, i
				if cost == 0 {
					break
				}
			}
		}
		s.jump = min(s.jump, off+1)
		node := &s.links[j]
		node.offset = uint16(off)
		node.triple = tripleAA(w, off)
		node.key = keyAA(node.triple, mask)
		b := &s.table[node.key]
		node.next, b.head = b.head, uint16(j+1)
		if b.cost < 255 {
			b.cost++
		}
	}
	for _, j := range ids {
		w, off := s.words[j], int(s.links[j].offset)
		// For an anchor d steps ahead, the current triple must equal the
		// one d steps before that anchor. Collisions only shorten jumps.
		for d := 1; d < s.jump; d++ {
			prev := &s.table[keyAA(tripleAA(w, off-d), mask)]
			prev.back = max(prev.back, uint8(s.jump-d))
		}
	}
}

func (s *indexAA) markAA(row []uint64, j int) {
	for j >= 0 {
		row[j>>6] |= uint64(1) << uint(j&63)
		j = int(s.links[j].duplicate) - 1
	}
}

func (s *indexAA) scanAA(f []byte, seq uint16, row []uint64) {
	mask := uint16(len(s.table) - 1)
	used := 0
	jump := s.jump
	for i := jump - 1; i+2 < len(f); i++ {
		code := tripleAA(f, i)
		b := &s.table[keyAA(code, mask)]
		if jump == 1 && b.head == 0 {
			continue
		}
		p := &b.head
		for *p != 0 {
			id := *p
			j := int(id) - 1
			node := &s.links[j]
			w := s.words[j]
			start := i - int(node.offset)
			end := start + len(w)
			if end <= len(f) && len(w) <= len(f) {
				found := start >= 0 && code == node.triple && bytes.Equal(f[start:end], w)
				if !found {
					if node.file != seq {
						node.file, node.misses = seq, 0
					}
					node.misses++
					if node.misses < 8 {
						p = &node.next
						continue
					}
					// A hot bucket gets bounded verification work per term.
					// All starts through this one have been excluded.
					found = bytes.Contains(f[max(0, start+1):], w)
				}
				if found {
					s.markAA(row, j)
				}
			}
			// Retire a hit, a resolved miss or an exhausted start range.
			*p = node.next
			s.removed[used] = id
			used++
		}
		if used == len(s.removed) {
			break
		}
		i += jump - 1 - int(b.back)
	}
	// Only restore the touched links. No whole-table reset per document.
	for _, id := range s.removed[:used] {
		node := &s.links[id-1]
		b := &s.table[node.key]
		node.next, b.head = b.head, id
	}
}

// One- and two-byte words have exact dense keys. Stop once all are present.
func (s *indexAA) shortAA(f []byte, width int, table []uint16, left int, row []uint64) {
	mask := uint16(len(table) - 1)
	key := uint16(f[0])
	for i := width - 1; i < len(f); i++ {
		key = (key<<8 | uint16(f[i])) & mask
		j := int(table[key]) - 1
		if j >= 0 && row[j>>6]&(uint64(1)<<uint(j&63)) == 0 {
			s.markAA(row, j)
			left--
			if left == 0 {
				break
			}
		}
	}
}

func matchAA(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	for _, f := range files {
		total += len(f)
		longest = max(longest, len(f))
	}
	if longest == 0 {
		return out
	}
	if len(words) <= 8 || total+len(files) <= 32768/len(words) {
		for i, f := range files {
			for j, w := range words {
				if bytes.Contains(f, w) {
					out[i*stride+j/64] |= uint64(1) << uint(j&63)
				}
			}
		}
		return out
	}
	s := indexAA{words: words, links: make([]linkAA, len(words))}
	seen := make(map[string]int, len(words))
	var groups [4][]int
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		if k, ok := seen[string(w)]; ok {
			s.links[j].duplicate, s.links[k].duplicate = s.links[k].duplicate, uint16(j+1)
			continue
		}
		seen[string(w)] = j
		k := min(3, len(w))
		groups[k] = append(groups[k], j)
	}
	var short [3][]uint16
	var direct []int
	for width := 1; width <= 3; width++ {
		ids := groups[width]
		if len(ids) <= 8 {
			direct = append(direct, ids...)
		} else if width == 3 {
			s.buildAA(files, total, ids)
		} else {
			table := make([]uint16, 1<<(8*width))
			for _, j := range ids {
				w := words[j]
				key := int(w[0])
				if width == 2 {
					key = key<<8 | int(w[1])
				}
				table[key] = uint16(j + 1)
			}
			short[width] = table
		}
	}
	for i, f := range files {
		if len(f) == 0 {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		for _, j := range direct {
			if bytes.Contains(f, words[j]) {
				s.markAA(row, j)
			}
		}
		for width := 1; width <= 2; width++ {
			if short[width] != nil {
				s.shortAA(f, width, short[width], len(groups[width]), row)
			}
		}
		if s.table != nil && len(f) >= s.shortest {
			s.scanAA(f, uint16(i+1), row)
		}
	}
	return out
}
