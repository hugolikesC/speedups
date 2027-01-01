package main

import "bytes"

// Word numbers are one based. Duplicates form a chain with their own bits.
func markBU(row []uint64, same []uint16, id uint16) {
	for ; id != 0; id = same[id] {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

type anchorBU struct {
	id, offset, key, next uint16
}

// Pairs are exact. Longer samples are folded into the same size table.
// Every candidate must pass a comparison against the complete word.
func keyBU(p []byte, width int) uint16 {
	var x uint32
	if width == 4 {
		_ = p[3]
		x = uint32(p[0]) | uint32(p[1])<<8 | uint32(p[2])<<16 | uint32(p[3])<<24
	} else {
		v := uint16(p[0]) | uint16(p[1])<<8
		if width == 2 {
			return v
		}
		x = uint32(v) | uint32(p[2])<<16
	}
	return uint16((x * 0x9e3779b1) >> 16)
}

// With shift k we visit offsets 0,k,2k,... in a document. For every
// possible start s, one word offset has residue -s mod k. Index the
// rarest window in EACH residue class so no hit can fall in a gap.
func planBU(words [][]byte, ids []uint16, sample []byte, width, shift int, table *[65536]uint16) ([]anchorBU, int) {
	if len(sample) > 8192 {
		mid := len(sample) / 2
		sample = sample[mid-4096 : mid+4096]
	}
	// At most 8*4096 links, plus the sentinel. Even adding one vote
	// per link to a single sampled frequency fits in uint16.
	anchors := make([]anchorBU, 1, 1+shift*len(ids))
	for pos := 0; pos+width <= len(sample); pos++ {
		table[keyBU(sample[pos:], width)]++
	}
	for {
		mass := 0
		for _, id := range ids {
			w := words[id-1]
			for r := 0; r < shift; r++ {
				best, at := keyBU(w[r:], width), r
				for i := r + shift; i+width <= len(w); i += shift {
					h := keyBU(w[i:], width)
					if table[h] < table[best] {
						best, at = h, i
					}
				}
				mass += int(table[best])
				table[best]++
				anchors = append(anchors, anchorBU{id: id, offset: uint16(at), key: best})
			}
		}
		if shift == 1 || mass <= len(sample)*shift/10 {
			break
		}
		// Common anchors can cost more to verify than a denser scan.
		// Undo tie-breaking votes to try a smaller shift on the same sample.
		for _, a := range anchors[1:] {
			table[a.key]--
		}
		shift /= 2
		anchors = anchors[:1]
	}
	clear(table[:]) // reuse the frequency table for bucket heads
	for i := 1; i < len(anchors); i++ {
		a := &anchors[i]
		a.next, table[a.key] = table[a.key], uint16(i)
	}
	return anchors, shift
}

func scanBU(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	var sample []byte
	total := 0
	if len(words) > 12 {
		for _, data := range files {
			total += len(data)
			if len(data) > len(sample) {
				sample = data
			}
		}
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for i, data := range files {
			if len(data) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(data, w) {
					out[i*stride+j/64] |= uint64(1) << uint(j&63)
				}
			}
		}
		return out
	}

	same := make([]uint16, len(words)+1)
	known := make(map[string]uint16, len(words))
	ids := make([]uint16, 0, len(words))
	var lengths [12]int
	for j, w := range words {
		if len(w) > len(sample) {
			continue
		}
		id := uint16(j + 1)
		if root := known[string(w)]; root != 0 {
			same[id], same[root] = same[root], id
			continue
		}
		known[string(w)] = id
		ids = append(ids, id)
		lengths[min(11, len(w))]++
	}

	// A lone short query need not constrain all the others.
	shortest := 2
	if lengths[2]+lengths[3] <= 1 {
		shortest = 4
	}
	for shortest < 11 && lengths[shortest] == 0 {
		shortest++
	}
	var letter, last [256]uint16
	indexed := ids[:0]
	for _, id := range ids {
		w := words[id-1]
		if len(w) == 1 && lengths[1] > 6 {
			letter[w[0]] = id
		} else if len(w) < shortest || len(ids)-lengths[1] <= 12 {
			for i, d := range files {
				if bytes.Contains(d, w) {
					markBU(out[i*stride:], same, id)
				}
			}
		} else {
			indexed = append(indexed, id)
		}
	}
	if lengths[1] > 6 {
		for i, data := range files {
			left := lengths[1]
			for _, c := range data {
				if id := letter[c]; id != 0 && last[c] != uint16(i+1) {
					markBU(out[i*stride:], same, id)
					last[c] = uint16(i + 1)
					left--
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

	// Fit at least two alignments when possible. The length histogram
	// caps the shortest at eleven, so a four-byte key shifts at most eight.
	width := min(4, max(2, shortest-1))
	head := new([65536]uint16)
	a, shift := planBU(words, indexed, sample, width, shortest-width+1, head)
	seen := make([]uint16, len(same))
	for i, d := range files {
		if len(d) < shortest {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		stamp := uint16(i + 1)
		left, work := len(indexed), 0
		var removed uint16
		limit := len(d) - width
	scan:
		for j := 0; j <= limit; j += shift {
			k := keyBU(d[j:], width)
			link := &head[k]
			for *link != 0 {
				idx := *link
				hit := &a[idx]
				id := hit.id
				if seen[id] != stamp {
					w := words[id-1]
					start := j - int(hit.offset)
					end := start + len(w)
					work++
					if work > 2*j+256 {
						// A biased sample or repetitive input can overload a
						// bucket. Replay this file and the rest exactly once.
						fallbackBU(files[i:], words, indexed, same, out[i*stride:], stride)
						return out
					}
					if start < 0 || end > len(d) || d[start] != w[0] || d[end-1] != w[len(w)-1] {
						link = &hit.next
						continue
					}
					work += len(w) >> 4
					if !bytes.Equal(d[start:end], w) {
						link = &hit.next
						continue
					}
					markBU(row, same, id)
					left--
					if left == 0 {
						break scan
					}
					seen[id] = stamp
				}
				// Retire this alignment lazily. Other alignments of a
				// matched word see the stamp before doing a comparison.
				*link = hit.next
				hit.next, removed = removed, idx
			}
		}
		for removed != 0 {
			hit := &a[removed]
			removed, hit.next, head[hit.key] = hit.next, head[hit.key], removed
		}
	}
	return out
}

// The fallback uses Aho-Corasick. Branching nodes alone need a dense
// table. There are fewer such nodes than leaves, hence fewer than 4096
// tables, even if the trie uses all 256 KiB of pattern bytes.
type nodeBU struct {
	edges                        *[256]int32
	child, sibling, fail, suffix int32
	term, seen                   uint16
	label                        byte
}

func edgeBU(nodes []nodeBU, s int32, b byte) int32 {
	if t := nodes[s].edges; t != nil {
		return t[b]
	}
	if u := nodes[s].child; u != 0 && nodes[u].label == b {
		return u
	}
	return 0
}

func followBU(nodes []nodeBU, s int32, b byte) int32 {
	for {
		u := edgeBU(nodes, s, b)
		if u != 0 || s == 0 {
			return u
		}
		s = nodes[s].fail
	}
}

func fallbackBU(files, words [][]byte, ids, same []uint16, out []uint64, stride int) {
	maxNodes := 1
	for _, id := range ids {
		maxNodes += len(words[id-1])
	}
	nodes := make([]nodeBU, 1, maxNodes)
	for _, id := range ids {
		var s int32
		for _, b := range words[id-1] {
			u := edgeBU(nodes, s, b)
			if u == 0 {
				u = int32(len(nodes))
				prev := nodes[s].child
				nodes = append(nodes, nodeBU{label: b, sibling: prev})
				if prev != 0 {
					if nodes[s].edges == nil {
						nodes[s].edges = new([256]int32)
						nodes[s].edges[nodes[prev].label] = prev
					}
					nodes[s].edges[b] = u
				}
				nodes[s].child = u
			}
			s = u
		}
		nodes[s].term = id
	}

	queue := make([]int32, 1, len(nodes))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := nodes[s].child; u != 0; u = nodes[u].sibling {
			queue = append(queue, u)
			if s != 0 {
				f := followBU(nodes, nodes[s].fail, nodes[u].label)
				nodes[u].fail = f
				if nodes[f].term == 0 {
					f = nodes[f].suffix
				}
				nodes[u].suffix = f
			}
		}
	}

	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		stamp := uint16(i + 1)
		left := len(ids)
		var s int32
		for _, b := range d {
			s = followBU(nodes, s, b)
			u := s
			if nodes[u].term == 0 {
				u = nodes[u].suffix
			}
			// A previously emitted terminal has already reported
			// every suffix in its chain for this file.
			for u != 0 && nodes[u].seen != stamp {
				markBU(row, same, nodes[u].term)
				nodes[u].seen = stamp
				left--
				u = nodes[u].suffix
			}
			if left == 0 {
				break
			}
		}
	}
}
