package main

import "bytes"

// A distinct word has a one-based representative and a list of equal terms.
type termG struct{ same, seen uint16 }

func markG(row []uint64, terms []termG, id uint16) {
	for ; id != 0; id = terms[id].same {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

type anchorG struct{ word, offset, key, next uint16 }

// At stride two or three project the low 5, 6, 5 bits of three bytes.
// The final center can lack a right neighbor. Its key uses zero there.
// At stride one the full pair ending at j fits in the same table.
func keyG(data []byte, j, hop int) uint16 {
	if hop == 1 {
		return uint16(data[j-1]) | uint16(data[j])<<8
	}
	k := uint16(data[j-1]&31) | uint16(data[j]&63)<<5
	if j+1 < len(data) {
		k |= uint16(data[j+1]) << 11
	}
	return k
}

func preferFirstG(score *[65536]uint16, first, end uint16) bool {
	earlier, later := 0, 0
	for v := uint16(0); v < 32; v++ {
		earlier += int(score[first|v])
		later += int(score[end|v<<11])
	}
	return earlier < later
}

func indexG(files, words [][]byte, ids []uint16, total int) (int, *[65536]uint16, []anchorG) {
	var small [5]int
	for _, id := range ids {
		if n := len(words[id-1]); n < 5 {
			small[n]++
		}
	}
	// A center at either end of a term needs 32 keys. Drop the
	// stride if too many terms would require these partial windows.
	hop, partial := 3, 2*small[3]+small[4]
	if small[2] > 0 || partial > 96 {
		hop, partial = 2, 2*small[2]+small[3]
	}
	if partial > 96 {
		hop, partial = 1, 0
	}

	// Sample only positions that the scan will actually visit. There
	// are at most 16384 samples plus one extra per file.
	score := new([65536]uint16)
	interval := hop * ((total + hop*16384 - 1) / (hop * 16384))
	for _, d := range files {
		for j := 1; j < len(d); j += interval {
			score[keyG(d, j, hop)]++
		}
	}
	heads := new([65536]uint16)
	// At most 3*4096 + 31*96 anchors, including the expanded windows.
	links := make([]anchorG, 1, 1+hop*len(ids)+31*partial)
	add := func(id uint16, offset int, key uint16) {
		links = append(links, anchorG{id, uint16(offset), key, heads[key]})
		heads[key] = uint16(len(links) - 1)
		score[key]++
	}
	for _, id := range ids {
		w := words[id-1]
		last := len(w) - 1
		if hop > 1 {
			last--
		}
		// Visited centers start at 1 and advance by hop. For a match
		// starting at s, we need an offset congruent to 1-s modulo hop.
		// Choose a rare window separately for each possible residue.
		for r := 1; r <= hop; r++ {
			if r > last {
				// Cover every unknown outside byte. When both ends have
				// the same residue, choose the less frequent pair.
				first := uint16(w[0]&63)<<5 | uint16(w[1])<<11
				end := keyG(w, len(w)-1, hop)
				offset, key, shift := r, end, 11
				if r == len(w) || r == hop && preferFirstG(score, first, end) {
					offset, key, shift = 0, first, 0
				}
				for v := uint16(0); v < 32; v++ {
					add(id, offset, key|v<<shift)
				}
			} else {
				best, key := r, keyG(w, r, hop)
				for j := r + hop; j <= last && score[key] != 0; j += hop {
					k := keyG(w, j, hop)
					if score[k] < score[key] {
						best, key = j, k
					}
				}
				add(id, best, key)
			}
		}
	}
	return hop, heads, links
}

// scanG returns one bit per input word in each document's row.
// Projected keys select candidates. Only full byte matches set bits.
func scanG(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, stride*len(files))
	total, longest := 0, 0
	if len(words) > 12 {
		for _, f := range files {
			total += len(f)
			longest = max(longest, len(f))
		}
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for i, d := range files {
			if len(d) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(d, w) {
					out[i*stride+j/64] |= 1 << (j & 63)
				}
			}
		}
		return out
	}

	terms := make([]termG, len(words)+1)
	ids := make([]uint16, 0, len(words))
	known := make(map[string]uint16, len(words))
	var single [256]uint16
	ones := 0
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		name := string(w)
		if first := known[name]; first != 0 {
			terms[id].same, terms[first].same = terms[first].same, id
			continue
		}
		known[name] = id
		if len(w) == 1 {
			single[w[0]], ones = id, ones+1
		} else {
			ids = append(ids, id)
		}
	}
	// Small sets of single bytes benefit from the library's byte scan.
	if ones > 0 && ones <= 8 {
		for b, id := range single {
			if id == 0 {
				continue
			}
			for i, d := range files {
				if bytes.IndexByte(d, byte(b)) >= 0 {
					markG(out[i*stride:], terms, id)
				}
			}
		}
	} else if ones > 0 {
		for i, d := range files {
			remain, stamp := ones, uint16(i+1)
			for _, c := range d {
				if id := single[c]; id != 0 && terms[id].seen != stamp {
					markG(out[i*stride:], terms, id)
					terms[id].seen = stamp
					remain--
					if remain == 0 {
						break
					}
				}
			}
		}
	}
	if len(ids) <= 12 {
		for i, d := range files {
			for _, id := range ids {
				if bytes.Contains(d, words[id-1]) {
					markG(out[i*stride:], terms, id)
				}
			}
		}
		return out
	}

	hop, heads, links := indexG(files, words, ids, total)
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		left, work, stamp := len(ids), 0, uint16(i+1)
		var removed uint16
		for j := 1; j < len(d) && left > 0; j += hop {
			ptr := &heads[keyG(d, j, hop)]
			for *ptr != 0 {
				ref := *ptr
				e := &links[ref]
				id := e.word
				if terms[id].seen != stamp {
					w := words[id-1]
					start := j - int(e.offset)
					end := start + len(w)
					if start < 0 || end > len(d) || d[start] != w[0] || d[end-1] != w[len(w)-1] || !bytes.Equal(d[start:end], w) {
						// Bound wasted probes even for a misleading sample.
						work += 1 + len(w)/32
						if work > j+512 {
							fallbackG(files[i:], words, ids, terms, out[i*stride:], stride)
							return out
						}
						ptr = &e.next
						continue
					}
					markG(row, terms, id)
					terms[id].seen = stamp
					left--
				}
				// Unlink this hit. Retire its other anchors on first use.
				*ptr = e.next
				e.next, removed = removed, ref
			}
		}
		for removed != 0 {
			e := &links[removed]
			removed, e.next, heads[e.key] = e.next, heads[e.key], removed
		}
	}
	return out
}

// Aho-Corasick replay adapted from the rare-pair implementation.
// Only branching nodes get tables, at most one per distinct word.
type stateG struct {
	table                        *[256]int32
	child, sibling, fail, output int32
	word, seen                   uint16
	label                        byte
}

func edgeG(t []stateG, s int32, c byte) int32 {
	if tab := t[s].table; tab != nil {
		return tab[c]
	}
	if u := t[s].child; u != 0 && t[u].label == c {
		return u
	}
	return 0
}

func followG(t []stateG, s int32, c byte) int32 {
	for {
		u := edgeG(t, s, c)
		if u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func fallbackG(files, words [][]byte, ids []uint16, terms []termG, out []uint64, stride int) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := make([]stateG, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := edgeG(t, s, c)
			if u == 0 {
				u = int32(len(t))
				prev := t[s].child
				t = append(t, stateG{label: c, sibling: prev})
				if prev != 0 {
					if t[s].table == nil {
						t[s].table = new([256]int32)
						t[s].table[t[prev].label] = prev
					}
					t[s].table[c] = u
				}
				t[s].child = u
			}
			s = u
		}
		t[s].word = id
	}
	queue := make([]int32, 1, len(t))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := t[s].child; u != 0; u = t[u].sibling {
			queue = append(queue, u)
			if s != 0 {
				f := followG(t, t[s].fail, t[u].label)
				t[u].fail = f
				if t[f].word == 0 {
					f = t[f].output
				}
				t[u].output = f
			}
		}
	}
	// The current row may already contain hits, so replay by OR.
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		stamp := uint16(i + 1)
		left := len(ids)
		var s int32
		for _, c := range d {
			s = followG(t, s, c)
			u := s
			if t[u].word == 0 {
				u = t[u].output
			}
			for u != 0 && t[u].seen != stamp {
				markG(row, terms, t[u].word)
				t[u].seen = stamp
				left--
				u = t[u].output
			}
			if left == 0 {
				break
			}
		}
	}
}
