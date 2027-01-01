package main

import (
	"bytes"
	"math/bits"
)

// IDs start at one. Only one copy of a repeated word enters the index.
type termAM struct{ same, next, key, off uint16 }

func emitAM(row []uint64, terms []termAM, id uint16) {
	for ; id != 0; id = terms[id].same {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

func pairAM(a, b byte) uint16 { return uint16(a) | uint16(b)<<8 }

// Mix the first and last pairs of a window. A collision only adds work:
// the complete word is checked against the original document.
func bucketAM(w []byte) uint16 {
	first := pairAM(w[0], w[1])
	if len(w) == 2 {
		return first
	}
	last := pairAM(w[len(w)-2], w[len(w)-1])
	v := uint32(first) | uint32(last)<<16
	return uint16((v * 2654435761) >> 18)
}

// Take short samples across the collection, carrying the sampling offset
// across files. Frequencies affect the choice of window, never membership.
func frequenciesAM(files [][]byte, total int) [256]uint64 {
	var freq [256]uint64
	offset, gap := 0, 64*((total+16383)/16384)
	for _, d := range files {
		for ; offset < len(d); offset += gap {
			for _, c := range d[offset:min(offset+64, len(d))] {
				freq[c]++
			}
		}
		offset -= len(d)
	}
	for i := range freq {
		freq[i]++ // one unseen byte need not erase its neighbor's contribution
	}
	return freq
}

// Estimate the cost of seeing any adjacent pair in each possible window.
// A sliding sum keeps selection linear, including for long common prefixes.
func windowAM(w []byte, hop int, freq *[256]uint64, heads []uint16) (off int, key uint16) {
	best, score := ^uint64(0), uint64(0)
	for end := 1; end < len(w); end++ {
		score += freq[w[end-1]] * freq[w[end]]
		if end < hop {
			continue
		}
		start := end - hop
		if start > 0 {
			score -= freq[w[start-1]] * freq[w[start]]
		}
		if score >= best {
			continue
		}
		k := bucketAM(w[start : end+1])
		cost := score
		if heads[k] != 0 {
			cost *= 2 // prefer spreading similar words across buckets
		}
		if cost < best {
			best, off, key = cost, start, k
		}
	}
	return off, key
}

func scanAM(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	for _, d := range files {
		total += len(d)
		longest = max(longest, len(d))
	}
	if total == 0 {
		return out
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for i, d := range files {
			if len(d) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(d, w) {
					out[i*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}

	terms := make([]termAM, len(words)+1)
	ids := make([]uint16, 0, len(words))
	known := make(map[string]uint16, len(words))
	var short [3]int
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
		ids = append(ids, id)
		if len(w) <= 2 {
			short[len(w)]++
		}
	}

	// Avoid scanning every byte for just a few singletons. Likewise a
	// stray two-byte term need not force a stride of one for all others.
	var single, seen [256]uint16
	hop, ones := 4, 0
	indexed := ids[:0]
	for _, id := range ids {
		w := words[id-1]
		if len(ids) <= 12 || (len(w) == 1 && short[1] <= 6) || (len(w) == 2 && short[2] <= 2) {
			for i, d := range files {
				if bytes.Contains(d, w) {
					emitAM(out[i*stride:], terms, id)
				}
			}
		} else if len(w) == 1 {
			single[w[0]] = id
			ones++
		} else {
			indexed = append(indexed, id)
			hop = min(hop, len(w)-1)
		}
	}
	if ones != 0 {
		for i, d := range files {
			left, stamp := ones, uint16(i+1)
			for _, c := range d {
				if id := single[c]; id != 0 && seen[c] != stamp {
					emitAM(out[i*stride:], terms, id)
					seen[c], left = stamp, left-1
					if left == 0 {
						break
					}
				}
			}
		}
	}
	if len(indexed) == 0 {
		return out
	}

	freq := frequenciesAM(files, total)
	masks := make([]byte, 1<<16)
	// Two-byte windows use their exact key. Longer ones use 14 bits.
	buckets := 1 << 14
	if hop == 1 {
		buckets = 1 << 16
	}
	heads := make([]uint16, buckets)
	for _, id := range indexed {
		w := words[id-1]
		off, key := windowAM(w, hop, &freq, heads)
		for k := 0; k < hop; k++ {
			masks[pairAM(w[off+k], w[off+k+1])] |= 1 << k
		}
		t := &terms[id]
		t.off, t.key, t.next = uint16(off), key, heads[key]
		heads[key] = id
	}

	// Each window contains exactly hop adjacent pairs, exactly one of
	// which starts at a multiple of hop. Its bit identifies the alignment.
	last := byte(1 << (hop - 1))
	for i, d := range files {
		if len(d) <= hop {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		var removed uint16
		work, left := 0, len(indexed)
		for p := 0; p+1 < len(d) && left > 0; p += hop {
			key := pairAM(d[p], d[p+1])
			if hop == 1 && heads[key] == 0 {
				continue
			}
			mask := masks[key]
			if mask == 0 {
				continue
			}
			// Nearby pairs must agree on the alignment except at the
			// ends of a window. Check file boundaries below.
			if hop > 1 && p > 0 {
				mask &= 1 | masks[pairAM(d[p-1], d[p])]<<1
			}
			if hop > 1 && p+2 < len(d) {
				mask &= last | masks[pairAM(d[p+1], d[p+2])]>>1
			}
			for ; mask != 0; mask &= mask - 1 {
				base := p - bits.TrailingZeros8(mask)
				if base < 0 || base+hop >= len(d) {
					continue
				}
				if hop > 1 {
					key = bucketAM(d[base : base+hop+1])
				}
				link := &heads[key]
				for *link != 0 {
					id := *link
					t := &terms[id]
					w := words[id-1]
					start := base - int(t.off)
					end := start + len(w)
					work++
					if work > p+512 {
						// OR makes replay of the current file idempotent.
						replayAM(files[i:], words, indexed, terms, out[i*stride:], stride)
						return out
					}
					if start < 0 || end > len(d) || d[start] != w[0] || d[end-1] != w[len(w)-1] {
						link = &t.next
						continue
					}
					work += len(w) >> 4
					if !bytes.Equal(d[start:end], w) {
						link = &t.next
						continue
					}
					emitAM(row, terms, id)
					left--
					*link = t.next
					t.next, removed = removed, id
				}
			}
		}
		for removed != 0 {
			t := &terms[removed]
			removed, t.next, heads[t.key] = t.next, heads[t.key], removed
		}
	}
	return out
}

// Aho-Corasick fallback for repetitive text. Single-child nodes need no
// table, and there are fewer branching nodes than distinct indexed words.
type nodeAM struct {
	table                        *[256]int32
	child, sibling, fail, output int32
	id, stamp                    uint16
	label                        byte
}

func edgeAM(nodes []nodeAM, s int32, c byte) int32 {
	if table := nodes[s].table; table != nil {
		return table[c]
	}
	if u := nodes[s].child; u != 0 && nodes[u].label == c {
		return u
	}
	return 0
}

func followAM(nodes []nodeAM, s int32, c byte) int32 {
	for {
		u := edgeAM(nodes, s, c)
		if u != 0 || s == 0 {
			return u
		}
		s = nodes[s].fail
	}
}

func replayAM(files, words [][]byte, ids []uint16, terms []termAM, out []uint64, stride int) {
	capacity := 1
	for _, id := range ids {
		capacity += len(words[id-1])
	}
	nodes := make([]nodeAM, 1, capacity)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := edgeAM(nodes, s, c)
			if u == 0 {
				u = int32(len(nodes))
				prev := nodes[s].child
				nodes = append(nodes, nodeAM{label: c, sibling: prev})
				if prev != 0 {
					if nodes[s].table == nil {
						nodes[s].table = new([256]int32)
						nodes[s].table[nodes[prev].label] = prev
					}
					nodes[s].table[c] = u
				}
				nodes[s].child = u
			}
			s = u
		}
		nodes[s].id = id
	}

	queue := make([]int32, 1, len(nodes))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := nodes[s].child; u != 0; u = nodes[u].sibling {
			queue = append(queue, u)
			if s != 0 {
				f := followAM(nodes, nodes[s].fail, nodes[u].label)
				nodes[u].fail = f
				if nodes[f].id == 0 {
					f = nodes[f].output
				}
				nodes[u].output = f
			}
		}
	}

	for i, d := range files {
		var s int32
		stamp, left := uint16(i+1), len(ids)
		for _, c := range d {
			s = followAM(nodes, s, c)
			u := s
			if nodes[u].id == 0 {
				u = nodes[u].output
			}
			// Visiting a terminal once emits all its terminal suffixes.
			for u != 0 && nodes[u].stamp != stamp {
				emitAM(out[i*stride:], terms, nodes[u].id)
				nodes[u].stamp = stamp
				left--
				u = nodes[u].output
			}
			if left == 0 {
				break
			}
		}
	}
}
