package main

import "bytes"

// Zero is the end of each chain. A representative carries all the result
// positions of a repeated word, independently of the chain for its bucket.
type entryAE struct {
	same, next, key, offset uint16
}

func markAE(row []uint64, entries []entryAE, id uint16) {
	for ; id != 0; id = entries[id].same {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

// ASCII pairs have distinct slots. Other pairs can alias them, so even a
// two-byte term has to pass an exact comparison. The same 32 KiB array
// serves first as a histogram and then as the heads of the active chains.
func slotAE(a, b byte) uint16 {
	return uint16(a) ^ (uint16(b&127) << 7)
}

// A rare endpoint is a cheap default unless its compressed slot already
// has traffic. A zero score anywhere is as good as we can get.
func anchorAE(w []byte, freq *[256]uint16, scores *[16384]uint16) int {
	best := scores[slotAE(w[0], w[1])]
	if len(w) == 2 || best == 0 || (best == 1 && freq[w[0]] <= 1) {
		return 0
	}
	last := len(w) - 1
	if freq[w[last]] <= 1 && scores[slotAE(w[last-1], w[last])] <= 1 {
		return last - 1
	}
	at := 0
	for j := 1; j < last; j++ {
		cost := scores[slotAE(w[j], w[j+1])]
		if cost == 0 {
			return j
		}
		if cost < best {
			at, best = j, cost
		}
	}
	return at
}

func indexAE(files, words [][]byte, ids []uint16, entries []entryAE, head *[16384]uint16, total int) {
	choices := 0
	for _, id := range ids {
		if len(words[id-1]) > 2 {
			choices++
		}
	}
	if choices != 0 {
		// Visit at most 512 windows across the whole collection, keeping
		// the sampling position across short files. Never read past EOF.
		var freq [256]uint16
		windows := min(512, 32+2*choices)
		step := max(32, ((total+windows-1)/windows)|1)
		pos := 0
		for _, d := range files {
			n := len(d) - 1
			if n <= 0 {
				continue
			}
			for ; pos < n; pos += step {
				freq[d[pos]]++
				stop := min(n, pos+32)
				for p := pos; p < stop; p++ {
					freq[d[p+1]]++
					head[slotAE(d[p], d[p+1])]++
				}
			}
			pos -= n
		}

		// Charging one extra count per anchor spreads ties. Even in a
		// single slot, 512*32 sampled pairs plus 4096 charges fit in uint16.
		for _, id := range ids {
			w := words[id-1]
			at := anchorAE(w, &freq, head)
			entries[id].offset = uint16(at)
			head[slotAE(w[at], w[at+1])]++
		}
		clear(head[:])
	}
	for _, id := range ids {
		e := &entries[id]
		w := words[id-1]
		e.key = slotAE(w[e.offset], w[e.offset+1])
		e.next, head[e.key] = head[e.key], id
	}
}

// scanAE returns a padded row of membership bits per file, with the first
// query in the low bit. Small batches use direct searches without an index.
func scanAE(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	if len(words) > 12 {
		for _, file := range files {
			total += len(file)
			longest = max(longest, len(file))
		}
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for f, d := range files {
			if len(d) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(d, w) {
					out[f*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}

	entries := make([]entryAE, len(words)+1)
	ids := make([]uint16, 0, len(words))
	known := make(map[string]uint16, len(words))
	var single [256]uint16
	var singles []uint16
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		var first uint16
		if len(w) == 1 {
			first = single[w[0]]
			if first == 0 {
				single[w[0]] = id
				singles = append(singles, id)
			}
		} else {
			first = known[string(w)]
			if first == 0 {
				known[string(w)] = id
				ids = append(ids, id)
			}
		}
		if first != 0 {
			entries[id].same, entries[first].same = entries[first].same, id
		}
	}

	if len(singles) > 0 {
		var seen [256]uint16
		for i, d := range files {
			row := out[i*stride : (i+1)*stride]
			if len(singles) <= 6 {
				for _, id := range singles {
					if bytes.IndexByte(d, words[id-1][0]) >= 0 {
						markAE(row, entries, id)
					}
				}
				continue
			}
			left, stamp := len(singles), uint16(i+1)
			for _, c := range d {
				if id := single[c]; id != 0 && seen[c] != stamp {
					markAE(row, entries, id)
					seen[c] = stamp
					left--
					if left == 0 {
						break
					}
				}
			}
		}
	}
	if len(ids) == 0 {
		return out
	}
	if len(ids) <= 12 {
		for i, d := range files {
			for _, id := range ids {
				if bytes.Contains(d, words[id-1]) {
					markAE(out[i*stride:], entries, id)
				}
			}
		}
		return out
	}
	searchAE(files, words, ids, entries, out, stride, total)
	return out
}

func searchAE(files, words [][]byte, ids []uint16, entries []entryAE, out []uint64, stride, total int) {
	var head [16384]uint16
	indexAE(files, words, ids, entries, &head, total)
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		work, left := 0, len(ids)
		var removed uint16
		for j := 1; j < len(d); j++ {
			key := slotAE(d[j-1], d[j])
			if head[key] == 0 {
				continue
			}
			link := &head[key]
			for *link != 0 {
				id := *link
				e := &entries[id]
				w := words[id-1]
				start := j - 1 - int(e.offset)
				end := start + len(w)
				work++
				hit := start >= 0 && end <= len(d) && d[start] == w[0] && d[end-1] == w[len(w)-1]
				if hit && len(w) > 2 {
					work += len(w) >> 4
					hit = bytes.Equal(d[start:end], w)
				}
				// A biased sample or many collisions can make probing
				// expensive. Restart this file once, retaining valid bits.
				if work > 2*j+256 {
					replayAE(files[i:], words, ids, entries, out[i*stride:], stride)
					return
				}
				if !hit {
					link = &e.next
					continue
				}
				markAE(row, entries, id)
				left--
				*link = e.next
				e.next, removed = removed, id
			}
			if left == 0 {
				break
			}
		}
		// Each hit left its bucket for the rest of this file. Restore only
		// those representatives before starting at the next file's byte zero.
		for removed != 0 {
			e := &entries[removed]
			removed, e.next, head[e.key] = e.next, head[e.key], removed
		}
	}
}

// Aho-Corasick fallback. Only branching states get dense child tables,
// of which there are fewer than the number of distinct words.
type nodeAE struct {
	edges                        *[256]int32
	child, sibling, fail, suffix int32
	id, seen                     uint16
	label                        byte
}

func edgeAE(nodes []nodeAE, s int32, c byte) int32 {
	if edges := nodes[s].edges; edges != nil {
		return edges[c]
	}
	if u := nodes[s].child; u != 0 && nodes[u].label == c {
		return u
	}
	return 0
}

func advanceAE(nodes []nodeAE, s int32, c byte) int32 {
	for {
		if u := edgeAE(nodes, s, c); u != 0 || s == 0 {
			return u
		}
		s = nodes[s].fail
	}
}

func replayAE(files, words [][]byte, ids []uint16, entries []entryAE, out []uint64, stride int) {
	capacity := 1
	for _, id := range ids {
		capacity += len(words[id-1])
	}
	nodes := make([]nodeAE, 1, capacity)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := edgeAE(nodes, s, c)
			if u == 0 {
				u = int32(len(nodes))
				prev := nodes[s].child
				nodes = append(nodes, nodeAE{label: c, sibling: prev})
				if prev != 0 {
					if nodes[s].edges == nil {
						nodes[s].edges = new([256]int32)
						nodes[s].edges[nodes[prev].label] = prev
					}
					nodes[s].edges[c] = u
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
				f := advanceAE(nodes, nodes[s].fail, nodes[u].label)
				nodes[u].fail = f
				if nodes[f].id == 0 {
					f = nodes[f].suffix
				}
				nodes[u].suffix = f
			}
		}
	}
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		stamp, left := uint16(i+1), len(ids)
		var s int32
		for _, c := range d {
			s = advanceAE(nodes, s, c)
			u := s
			if nodes[u].id == 0 {
				u = nodes[u].suffix
			}
			// A reported suffix has already reported all of its suffixes.
			for u != 0 && nodes[u].seen != stamp {
				markAE(row, entries, nodes[u].id)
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
