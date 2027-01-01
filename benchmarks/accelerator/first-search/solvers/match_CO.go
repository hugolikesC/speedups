package main

import (
	"bytes"
	"math/bits"
)

// One representative per distinct literal. Equal terms in one output
// word share a mask. The other output words are linked through more.
type termCO struct {
	mask               uint64
	more, next, offset uint16
}

func markCO(row []uint64, terms []termCO, id int) {
	for {
		row[id>>6] |= terms[id].mask
		if terms[id].more == 0 {
			return
		}
		id = int(terms[id].more) - 1
	}
}

// Keep the exact bytes as well as the hash bucket.
func gramCO(b []byte, q int) uint32 {
	if q == 4 {
		_ = b[3]
		return uint32(b[0]) | uint32(b[1])<<8 | uint32(b[2])<<16 | uint32(b[3])<<24
	}
	if q == 2 {
		return uint32(b[0]) | uint32(b[1])<<8
	}
	return uint32(b[0])
}

type slotCO struct {
	code, frequency   uint32
	head, file, tries uint16
	shorten           uint8
}

// Retire an anchor for this file once each attached term is settled.
// The fallback budget grows with file length, so occasional false hits
// on a large document need not trigger another scan.
func (s *slotCO) resolveCO(b []byte, i int, serial uint16, words [][]byte, terms []termCO, row []uint64) bool {
	if s.file != serial {
		s.file, s.tries = serial, uint16(8+len(b)/2048)
	}
	s.tries--
	complete := true
	for link := s.head; link != 0; {
		id := int(link) - 1
		t := terms[id]
		link = t.next
		if row[id>>6]&t.mask != 0 {
			continue
		}
		w := words[id]
		start := i - int(t.offset)
		if start > len(b)-len(w) {
			continue
		}
		// After frequent false hits, finish the remaining
		// suffix once with the library search. All earlier
		// starts were already checked or ruled out.
		if s.tries == 0 {
			if !bytes.Contains(b[max(start, 0):], w) {
				continue
			}
		} else if start < 0 || !bytes.Equal(b[start:start+len(w)], w) {
			complete = false
			continue
		}
		markCO(row, terms, id)
	}
	if complete {
		s.tries = 0
	}
	return complete
}

func groupCO(files, words [][]byte, ids []int, terms []termCO, q, stride int, out []uint64) {
	if len(ids) == 0 {
		return
	}
	if len(ids) <= 8 || (q == 1 && len(ids) <= 32) {
		for f, b := range files {
			if len(b) < q {
				continue
			}
			row := out[f*stride:]
			for _, id := range ids {
				if bytes.Contains(b, words[id]) {
					markCO(row, terms, id)
				}
			}
		}
		return
	}
	// The table is at most 1/16 full. Probing identifies the exact
	// anchor. Frequencies and safe skip distances use the home cell.
	width := bits.Len(uint(len(ids)-1)) + 4
	table := make([]slotCO, 1<<width)
	shift := 32 - width
	hash := func(k uint32) int { return int((k * 0x9e3779b1) >> shift) }
	slot := func(h int, k uint32) *slotCO {
		for table[h].head != 0 && table[h].code != k {
			// An odd increment visits every cell of a power-of-two table.
			h = (h + int(uint16(k^(k>>16))|1)) & (len(table) - 1)
		}
		return &table[h]
	}

	// Use term frequencies and a bounded document sample only to
	// choose the exact subword to inspect.
	shortest := len(words[ids[0]])
	for _, id := range ids {
		w := words[id]
		shortest = min(shortest, len(w))
		if q > 1 {
			for j := len(w) - q; j >= 0; j-- {
				table[hash(gramCO(w[j:], q))].frequency++
			}
		}
	}
	if q > 1 {
		budget := min(4096, 32*len(ids))
		for _, b := range files {
			take := max(0, min(budget, len(b)-q+1))
			for i := 0; i < take; i++ {
				table[hash(gramCO(b[i:], q))].frequency += 8
			}
			budget -= take
			if budget == 0 {
				break
			}
		}
	}
	back := min(24, shortest-q)
	anchors, lead := 0, back
	for _, id := range ids {
		w := words[id]
		best := ^uint32(0)
		pos := len(w) - q
		for j := pos; j >= 0; j-- {
			score := table[hash(gramCO(w[j:], q))].frequency
			if j < back { // prefer room for a longer skip
				score += 16
			}
			if score < best {
				pos, best = j, score
			}
			if best <= 1 {
				break
			}
		}
		lead = min(lead, pos)
		code := gramCO(w[pos:], q)
		cell := slot(hash(code), code)
		if cell.head == 0 {
			anchors++
		}
		terms[id].offset = uint16(pos)
		terms[id].next = cell.head
		cell.code, cell.head = code, uint16(id+1)
	}
	// Every anchor has at least lead preceding bytes. If one occurs
	// d positions ahead, 1 <= d <= lead, the current gram must occur
	// d positions before it in its word. Collisions only shorten skips.
	for _, id := range ids {
		w, pos := words[id], int(terms[id].offset)
		for d := 1; d <= lead; d++ {
			cell := &table[hash(gramCO(w[pos-d:], q))]
			cell.shorten = max(cell.shorten, uint8(lead+1-d))
		}
	}
	for f, b := range files {
		if len(b) < shortest {
			continue
		}
		row := out[f*stride:]
		serial := uint16(f + 1)
		pending := anchors
		for i := lead; i <= len(b)-q; i++ {
			key := gramCO(b[i:], q)
			h := hash(key)
			cell := slot(h, key)
			if cell.head != 0 && (cell.file != serial || cell.tries != 0) &&
				cell.resolveCO(b, i, serial, words, terms, row) {
				pending--
				if pending == 0 {
					break
				}
			}
			if lead != 0 {
				i += lead - int(table[h].shorten)
			}
		}
	}
}

func matchCO(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	if len(words) > 12 {
		for _, b := range files {
			total += len(b)
			longest = max(longest, len(b))
		}
		if total == 0 {
			return out
		}
	}
	if len(words) <= 12 || total < 65536/len(words) || (len(files) < 8 && total < 512) {
		for f, b := range files {
			if len(b) == 0 {
				continue
			}
			row := out[f*stride:]
			for j, w := range words {
				if len(w) <= len(b) && bytes.Contains(b, w) {
					row[j>>6] |= uint64(1) << uint(j&63)
				}
			}
		}
		return out
	}
	terms := make([]termCO, len(words))
	seen := make(map[string]int, len(words))
	for j := len(words) - 1; j >= 0; j-- {
		w := words[j]
		if len(w) > longest {
			continue
		}
		key := string(w)
		mask := uint64(1) << uint(j&63)
		if prior, ok := seen[key]; ok {
			if prior>>6 == j>>6 {
				terms[prior].mask |= mask
				continue
			}
			terms[j].more = uint16(prior + 1)
		}
		terms[j].mask = mask
		seen[key] = j
	}
	// Separate short terms so longer ones can use four-byte anchors.
	var groups [3][]int
	for _, id := range seen {
		g := min(2, bits.Len(uint(len(words[id])))-1)
		groups[g] = append(groups[g], id)
	}
	for g, ids := range groups {
		groupCO(files, words, ids, terms, 1<<g, stride, out)
	}
	return out
}
