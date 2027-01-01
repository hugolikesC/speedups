package main

import (
	"bytes"
	"math/bits"
)

// Each 16-byte record covers words up to six bytes in full. Longer
// words need the original interior only when both end pairs match.
type termBO struct {
	ends                           uint32
	size, at, key, next, same, mid uint16
}

func pairBO(data []byte, i int) uint16 {
	return uint16(data[i]) | uint16(data[i+1])<<8
}

func endsBO(data []byte) uint32 {
	return uint32(pairBO(data, 0)) | uint32(pairBO(data, len(data)-2))<<16
}

func markBO(row []uint64, rec []termBO, id uint16) {
	for ; id != 0; id = rec[id].same {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

func scanBO(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	if len(words) > 12 {
		for _, d := range files {
			total += len(d)
			longest = max(longest, len(d))
		}
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for f, d := range files {
			if len(d) == 0 {
				continue
			}
			for i, w := range words {
				if bytes.Contains(d, w) {
					out[f*stride+i/64] |= 1 << uint(i&63)
				}
			}
		}
		return out
	}
	return indexBO(files, words, out, stride, total, longest)
}

// Keep the slot table off the stack of the small direct path.
func indexBO(files, words [][]byte, out []uint64, stride, total, longest int) []uint64 {
	// Intern by a direct slot for the first distinct term. Only
	// collisions need a map. Equality always checks the whole word.
	rec := make([]termBO, len(words)+1)
	ids := make([]uint16, 0, len(words))
	var slot [8192]uint16
	var extra map[string]uint16
	var single [256]uint16
	var few [8]byte
	ones := 0
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		var dup uint16
		if len(w) == 1 {
			dup = single[w[0]]
			if dup == 0 {
				single[w[0]] = id
				if ones < len(few) {
					few[ones] = w[0]
				}
				ones++
			}
		} else {
			ends := endsBO(w)
			key := ((ends ^ uint32(len(w))*65537) * 2654435761) >> 19
			first := slot[key]
			switch {
			case first == 0:
				slot[key] = id
			case rec[first].ends == ends && bytes.Equal(words[first-1], w):
				dup = first
			default:
				if extra == nil {
					extra = make(map[string]uint16)
				}
				dup = extra[string(w)]
				if dup == 0 {
					extra[string(w)] = id
				}
			}
			if dup == 0 {
				rec[id].size, rec[id].ends = uint16(len(w)), ends
				if len(w) == 5 || len(w) == 6 {
					rec[id].mid = pairBO(w, 2)
				}
				ids = append(ids, id)
			}
		}
		if dup != 0 {
			rec[id].same, rec[dup].same = rec[dup].same, id
		}
	}
	if ones > 0 && ones <= len(few) {
		// A few rare single bytes need no per-position bookkeeping.
		for f, d := range files {
			for _, c := range few[:ones] {
				if bytes.IndexByte(d, c) >= 0 {
					markBO(out[f*stride:], rec, single[c])
				}
			}
		}
	} else if ones > 0 {
		var seen [256]uint16
		for f, d := range files {
			left, stamp := ones, uint16(f+1)
			for _, c := range d {
				if id := single[c]; id != 0 && seen[c] != stamp {
					markBO(out[f*stride:], rec, id)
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
		for f, d := range files {
			for _, id := range ids {
				if bytes.Contains(d, words[id-1]) {
					markBO(out[f*stride:], rec, id)
				}
			}
		}
		return out
	}

	// Sample at most 16 KiB plus one strip, retaining file boundaries.
	// The same 128 KiB table then becomes the direct index of anchors.
	head := make([]uint16, 1<<16)
	// Odd spacing avoids alignment with power-of-two record sizes.
	step := 16*((total+16383)>>14) + 1
	start := 0
	for _, d := range files {
		for ; start < len(d); start += step {
			end := min(start+16, len(d)-1)
			for i := start; i < end; i++ {
				head[pairBO(d, i)]++
			}
		}
		start -= len(d)
	}
	for _, id := range ids {
		w := words[id-1]
		k, at := pairBO(w, 0), 0
		best := head[k]
		// Stop at the first unseen pair. Charge it once to spread ties.
		for i := 1; best != 0 && i+1 < len(w); i++ {
			key := pairBO(w, i)
			if score := head[key]; score < best {
				k, at, best = key, i, score
			}
		}
		head[k] = best + 1
		rec[id].key, rec[id].at = k, uint16(at)
	}
	clear(head)
	for _, id := range ids {
		e := &rec[id]
		e.next, head[e.key] = head[e.key], id
	}
	for f, d := range files {
		row := out[f*stride : (f+1)*stride]
		work, left := 0, len(ids)
		var removed uint16
		for pos := 0; pos+1 < len(d) && left != 0; pos++ {
			var id uint16
			if pos+4 < len(d) {
				// Check four positions together. Take only the first live
				// bucket because a successful match can unlink its record.
				p := d[pos : pos+5]
				mask := uint64(head[pairBO(p, 0)]) | uint64(head[pairBO(p, 1)])<<16 |
					uint64(head[pairBO(p, 2)])<<32 | uint64(head[pairBO(p, 3)])<<48
				if mask == 0 {
					pos += 3
					continue
				}
				shift := bits.TrailingZeros64(mask) & 48 // start of first nonzero 16-bit lane
				pos += shift >> 4
				id = uint16(mask >> shift)
			} else {
				id = head[pairBO(d, pos)]
			}
			var prev uint16
			for id != 0 {
				e := &rec[id]
				next := e.next
				lo := pos - int(e.at)
				hi := lo + int(e.size)
				// A pair is exact. Two end pairs cover up to four bytes.
				match := e.size == 2
				work++
				if !match && lo >= 0 && hi <= len(d) && endsBO(d[lo:hi]) == e.ends {
					if e.size <= 6 {
						match = e.size <= 4 || pairBO(d, lo+2) == e.mid
					} else {
						work += int(e.size) >> 4
						match = bytes.Equal(d[lo+2:hi-2], words[id-1][2:e.size-2])
					}
				}
				// Limit probes and interior comparisons even on a bad sample.
				if work > 2*pos+256 {
					replayBO(files[f:], words, ids, rec, out[f*stride:], stride)
					return out
				}
				if match {
					markBO(row, rec, id)
					left--
					if prev == 0 {
						head[e.key] = next
					} else {
						rec[prev].next = next
					}
					e.next, removed = removed, id
				} else {
					prev = id
				}
				id = next
			}
		}
		// Restore only the terms found in this file.
		for removed != 0 {
			e := &rec[removed]
			removed, e.next, head[e.key] = e.next, head[e.key], removed
		}
	}
	return out
}

// For excessive probes switch to a trie with failure links. A trie of
// at most 4096 words needs fewer than 4096 branching tables (4 MiB).
type nodeBO struct {
	edges                        *[256]int32
	first, sibling, fail, suffix int32
	word, seen                   uint16
	letter                       byte
}

func childBO(nodes []nodeBO, s int32, b byte) int32 {
	if tab := nodes[s].edges; tab != nil {
		return tab[b]
	}
	if v := nodes[s].first; v != 0 && nodes[v].letter == b {
		return v
	}
	return 0
}

func advanceBO(nodes []nodeBO, s int32, b byte) int32 {
	for {
		u := childBO(nodes, s, b)
		if u != 0 || s == 0 {
			return u
		}
		s = nodes[s].fail
	}
}

func replayBO(files, words [][]byte, ids []uint16, rec []termBO, out []uint64, stride int) {
	capacity := 1
	for _, id := range ids {
		capacity += len(words[id-1])
	}
	nodes := make([]nodeBO, 1, capacity)
	for _, id := range ids {
		var parent int32
		for _, b := range words[id-1] {
			v := childBO(nodes, parent, b)
			if v == 0 {
				v = int32(len(nodes))
				prev := nodes[parent].first
				nodes = append(nodes, nodeBO{sibling: prev, letter: b})
				if prev != 0 {
					if nodes[parent].edges == nil {
						nodes[parent].edges = new([256]int32)
						nodes[parent].edges[nodes[prev].letter] = prev
					}
					nodes[parent].edges[b] = v
				}
				nodes[parent].first = v
			}
			parent = v
		}
		nodes[parent].word = id
	}
	queue := make([]int32, 1, len(nodes))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for v := nodes[s].first; v != 0; v = nodes[v].sibling {
			queue = append(queue, v)
			if s != 0 {
				u := advanceBO(nodes, nodes[s].fail, nodes[v].letter)
				nodes[v].fail = u
				if nodes[u].word == 0 {
					u = nodes[u].suffix
				}
				nodes[v].suffix = u
			}
		}
	}
	// Replaying the interrupted document is idempotent. Walking to an
	// already marked suffix means all its suffixes were also reported.
	for f, d := range files {
		row := out[f*stride : (f+1)*stride]
		tag, left := uint16(f+1), len(ids)
		var s int32
		for _, b := range d {
			s = advanceBO(nodes, s, b)
			v := s
			if nodes[v].word == 0 {
				v = nodes[v].suffix
			}
			for v != 0 && nodes[v].seen != tag {
				markBO(row, rec, nodes[v].word)
				nodes[v].seen = tag
				left--
				v = nodes[v].suffix
			}
			if left == 0 {
				break
			}
		}
	}
}
