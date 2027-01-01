package main

import (
	"bytes"
	"math/bits"
)

// A one-based id represents a distinct word. All copies share one
// search, with a separate link for the other terms at its anchor.
type termV struct {
	same, next  uint16
	key, before uint16
}

func emitV(row []uint64, terms []termV, id uint16) {
	for ; id != 0; id = terms[id].same {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

func pairV(a, b byte) uint16 { return uint16(a) | uint16(b)<<8 }

// The count table becomes the head table once all offsets are chosen.
// A live flag distinguishes a head from an unused sample count.
func indexV(files, words [][]byte, ids []uint16, terms []termV, total int,
	heads *[65536]uint16, live *[65536]byte) {
	// Sample at most 32768 pairs. Carry the gap between samples across
	// documents, without ever sampling a pair across a boundary.
	gap := 16 * (total >> 15)
	next, remaining := 0, 32768
	for _, d := range files {
		n := max(0, len(d)-1)
		for next < n && remaining > 0 {
			stop := min(n, next+min(remaining, 16))
			remaining -= stop - next
			for ; next < stop; next++ {
				heads[pairV(d[next], d[next+1])]++
			}
			next += gap
		}
		next -= n
		if remaining == 0 {
			break
		}
	}
	// Prefer rare pairs. Charging one more count per chosen anchor
	// spreads ties and keeps all counts at or below 32768 + 4096.
	for _, id := range ids {
		w := words[id-1]
		best, offset := pairV(w[0], w[1]), 0
		count := heads[best]
		for p := 1; count != 0 && p+1 < len(w); p++ {
			key := pairV(w[p], w[p+1])
			if score := heads[key]; score < count {
				best, offset, count = key, p, score
			}
		}
		heads[best] = count + 1
		terms[id].key, terms[id].before = best, uint16(offset)
	}
	for _, id := range ids {
		t := &terms[id]
		key := t.key
		if live[key] != 0 {
			t.next = heads[key]
		}
		heads[key], live[key] = id, 1
	}
}

// scanV returns one row of presence bits per document, in word order.
// Small requests use direct searches without allocating the pair index.
func scanV(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, stride*len(files))
	total, longest := 0, 0
	if len(words) > 12 {
		for _, d := range files {
			total += len(d)
			longest = max(longest, len(d))
		}
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for i, d := range files {
			if len(d) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(d, w) {
					out[i*stride+j/64] |= uint64(1) << uint(j&63)
				}
			}
		}
		return out
	}

	terms := make([]termV, len(words)+1)
	ids := make([]uint16, 0, len(words))
	known := make(map[string]uint16, len(words))
	var single [256]uint16
	ones := 0
	shortest := longest + 1
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := known[string(w)]; first != 0 {
			terms[id].same, terms[first].same = terms[first].same, id
			continue
		}
		known[string(w)] = id
		if len(w) == 1 {
			single[w[0]], ones = id, ones+1
		} else {
			ids = append(ids, id)
			shortest = min(shortest, len(w))
		}
	}

	if ones > 0 && ones <= 8 {
		for c, id := range single {
			if id == 0 {
				continue
			}
			for i, d := range files {
				if bytes.IndexByte(d, byte(c)) >= 0 {
					emitV(out[i*stride:], terms, id)
				}
			}
		}
	} else if ones > 0 {
		var seen [256]uint16
		for i, d := range files {
			stamp, left := uint16(i+1), ones
			for _, c := range d {
				if id := single[c]; id != 0 && seen[c] != stamp {
					emitV(out[i*stride:], terms, id)
					seen[c] = stamp
					left--
					if left == 0 {
						break
					}
				}
			}
		}
	}
	if len(ids) <= 12 {
		for i, d := range files {
			if len(d) < shortest {
				continue
			}
			for _, id := range ids {
				if bytes.Contains(d, words[id-1]) {
					emitV(out[i*stride:], terms, id)
				}
			}
		}
		return out
	}
	return searchV(files, words, ids, terms, total, shortest, stride, out)
}

func searchV(files, words [][]byte, ids []uint16, terms []termV, total, shortest, stride int, out []uint64) []uint64 {
	var heads [65536]uint16
	var live [65536]byte
	indexV(files, words, ids, terms, total, &heads, &live)
	for i, d := range files {
		if len(d) < shortest {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		// Charge one per probe plus one per 16 bytes of full comparison.
		// Switch once if that work outgrows the scanned prefix.
		left, probes := len(ids), 0
		var removed uint16
	blocks:
		for base := 0; base+1 < len(d); base += 8 {
			var hits byte
			if base+8 < len(d) {
				// Nine bytes give eight pair starts. Pack them into one
				// mask before touching any lists or checking any words.
				b := d[base : base+9]
				lo := live[pairV(b[0], b[1])] | live[pairV(b[1], b[2])]<<1 |
					live[pairV(b[2], b[3])]<<2 | live[pairV(b[3], b[4])]<<3
				hi := live[pairV(b[4], b[5])] | live[pairV(b[5], b[6])]<<1 |
					live[pairV(b[6], b[7])]<<2 | live[pairV(b[7], b[8])]<<3
				hits = lo | hi<<4
			} else {
				for p := base; p+1 < len(d); p++ {
					hits |= live[pairV(d[p], d[p+1])] << uint(p-base)
				}
			}
			for hits != 0 {
				p := base + bits.TrailingZeros8(hits)
				hits &= hits - 1
				key := pairV(d[p], d[p+1])
				// Re-read the current head. An earlier hit in this same
				// block may have removed one or all words at this pair.
				link := &heads[key]
				for *link != 0 {
					id := *link
					t := &terms[id]
					w := words[id-1]
					start := p - int(t.before)
					end := start + len(w)
					probes++
					match := len(w) == 2
					if !match && start >= 0 && end <= len(d) && d[start] == w[0] && d[end-1] == w[len(w)-1] {
						probes += len(w) >> 4
						match = bytes.Equal(d[start:end], w)
					}
					if probes > 2*p+256 {
						// Prior hits in this document can safely be set again.
						replayV(files[i:], words, ids, terms, out[i*stride:], stride)
						return out
					}
					if !match {
						link = &t.next
						continue
					}
					emitV(row, terms, id)
					*link = t.next
					if heads[key] == 0 {
						live[key] = 0
					}
					t.next, removed = removed, id
					left--
					if left == 0 {
						break blocks
					}
				}
			}
		}
		// Restore only the terms found here, including their live bits.
		for removed != 0 {
			id := removed
			t := &terms[id]
			removed, t.next = t.next, heads[t.key]
			heads[t.key], live[t.key] = id, 1
		}
	}
	return out
}

// If failed verification is expensive, use a suffix-linked trie for
// the rest of the request. Only branching nodes allocate a dense table,
// so fewer than len(ids) tables are needed even for long words.
type nodeV struct {
	edges                     *[256]int32
	first, next, fail, suffix int32
	terminal, seen            uint16
	letter                    byte
}

func edgeV(nodes []nodeV, s int32, c byte) int32 {
	if table := nodes[s].edges; table != nil {
		return table[c]
	}
	if u := nodes[s].first; u != 0 && nodes[u].letter == c {
		return u
	}
	return 0
}

func advanceV(nodes []nodeV, s int32, c byte) int32 {
	for {
		u := edgeV(nodes, s, c)
		if u != 0 || s == 0 {
			return u
		}
		s = nodes[s].fail
	}
}

func replayV(files, words [][]byte, ids []uint16, terms []termV, out []uint64, stride int) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	nodes := make([]nodeV, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := edgeV(nodes, s, c)
			if u == 0 {
				u = int32(len(nodes))
				first := nodes[s].first
				nodes = append(nodes, nodeV{letter: c, next: first})
				if first != 0 {
					if nodes[s].edges == nil {
						nodes[s].edges = new([256]int32)
						nodes[s].edges[nodes[first].letter] = first
					}
					nodes[s].edges[c] = u
				}
				nodes[s].first = u
			}
			s = u
		}
		nodes[s].terminal = id
	}
	queue := make([]int32, 1, len(nodes))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := nodes[s].first; u != 0; u = nodes[u].next {
			queue = append(queue, u)
			if s == 0 {
				continue
			}
			f := advanceV(nodes, nodes[s].fail, nodes[u].letter)
			nodes[u].fail = f
			if nodes[f].terminal == 0 {
				f = nodes[f].suffix
			}
			nodes[u].suffix = f
		}
	}
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		stamp, left := uint16(i+1), len(ids)
		var s int32
		for _, c := range d {
			s = advanceV(nodes, s, c)
			u := s
			if nodes[u].terminal == 0 {
				u = nodes[u].suffix
			}
			// A previous visit already emitted the entire suffix chain.
			for u != 0 && nodes[u].seen != stamp {
				nodes[u].seen = stamp
				emitV(row, terms, nodes[u].terminal)
				left--
				u = nodes[u].suffix
			}
			if left == 0 {
				break
			}
		}
	}
}
