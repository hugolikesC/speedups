package main

import "bytes"

// Word IDs and bucket links start at one. Equal words share one
// representative but their bits are all written on the first match.
type batchBW struct {
	words  [][]byte
	same   []uint16
	out    []uint64
	stride int
}

func (b *batchBW) markBW(row []uint64, id uint16) {
	for ; id != 0; id = b.same[id] {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

func scanBW(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, stride*len(files))
	total, longest := 0, 0
	if len(words) > 12 {
		for _, d := range files {
			total, longest = total+len(d), max(longest, len(d))
		}
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for f, d := range files {
			if len(d) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(d, w) {
					out[f*stride+j/64] |= uint64(1) << uint(j&63)
				}
			}
		}
		return out
	}

	b := batchBW{words, make([]uint16, len(words)+1), out, stride}
	known := make(map[string]uint16, len(words))
	var singles, short, long []uint16
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := known[string(w)]; first != 0 {
			b.same[id], b.same[first] = b.same[first], id
			continue
		}
		known[string(w)] = id
		switch {
		case len(w) == 1:
			singles = append(singles, id)
		case len(w) <= 4:
			short = append(short, id)
		default:
			long = append(long, id)
		}
	}
	// Short words must not dictate the sampling stride for long words.
	b.groupBW(files, singles, total)
	b.groupBW(files, short, total)
	b.groupBW(files, long, total)
	return out
}

type anchorBW struct{ id, offset, next, key uint16 }

// Use the same four-byte load for every width in the interior.
// The mask drops any bytes after the gram, even at the end of a word.
func keyBW(d []byte, mask, mult uint32) uint16 {
	var x uint32
	if len(d) >= 4 {
		x = uint32(d[0]) | uint32(d[1])<<8 | uint32(d[2])<<16 | uint32(d[3])<<24
	} else {
		x = uint32(d[0]) | uint32(d[1])<<8
		if len(d) == 3 {
			x |= uint32(d[2]) << 16
		}
	}
	return uint16(((x & mask) * mult) >> 16)
}

func (b *batchBW) groupBW(files [][]byte, ids []uint16, total int) {
	if len(ids) == 0 {
		return
	}
	if len(ids) <= 8 {
		for f, d := range files {
			for _, id := range ids {
				if bytes.Contains(d, b.words[id-1]) {
					b.markBW(b.out[f*b.stride:], id)
				}
			}
		}
		return
	}
	if len(b.words[ids[0]-1]) == 1 {
		var one, seen [256]uint16
		for _, id := range ids {
			one[b.words[id-1][0]] = id
		}
		for f, d := range files {
			left, stamp := len(ids), uint16(f+1)
			for _, c := range d {
				if id := one[c]; id != 0 && seen[c] != stamp {
					b.markBW(b.out[f*b.stride:], id)
					seen[c], left = stamp, left-1
					if left == 0 {
						break
					}
				}
			}
		}
		return
	}

	minLen, maxLen := 1024, 0
	for _, id := range ids {
		n := len(b.words[id-1])
		minLen, maxLen = min(minLen, n), max(maxLen, n)
	}
	// Large groups trade one position of stride for a more selective
	// key. Short groups can use pairs even for three-byte terms.
	width := min(4, minLen)
	if len(ids) <= 128 && minLen >= 3 && minLen < 7 {
		width--
	}
	step := min(8, minLen-width+1)
	mask := ^uint32(0) >> (8 * (4 - width))
	mult := uint32(2654435761)
	if width == 2 {
		mult = 1 << 16 // Exact pair key. Wider grams require verification.
	}

	// A match starting at s has an aligned gram at every word offset
	// congruent to -s modulo step. Pick just one offset per residue,
	// using frequencies sampled at aligned positions to reduce probes.
	var counts []uint16
	if maxLen > step+width-1 {
		// Fewer than 2^14 samples plus at most one extra per file.
		// Even adding all 8*4096 anchors stays inside uint16.
		counts = make([]uint16, 1<<16)
		skip := step * (1 + total/(step<<14))
		for _, d := range files {
			if len(d) < minLen {
				continue
			}
			for j := 0; j+width <= len(d); j += skip {
				counts[keyBW(d[j:], mask, mult)]++
			}
		}
	}
	head := make([]uint16, 1<<16)
	refs := make([]anchorBW, 1, 1+step*len(ids))
	for _, id := range ids {
		w := b.words[id-1]
		for r := 0; r < step; r++ {
			best, key := r, keyBW(w[r:], mask, mult)
			if counts != nil {
				for k := r + step; k+width <= len(w) && counts[key] != 0; k += step {
					h := keyBW(w[k:], mask, mult)
					if counts[h] < counts[key] {
						best, key = k, h
					}
				}
				counts[key]++
			}
			refs = append(refs, anchorBW{id, uint16(best), head[key], key})
			head[key] = uint16(len(refs) - 1)
		}
	}

	seen := make([]uint16, len(b.same))
	for f, d := range files {
		if len(d) < minLen {
			continue
		}
		left, work, stamp := len(ids), 0, uint16(f+1)
		row := b.out[f*b.stride:]
		var removed uint16
	search:
		for j := 0; j+width <= len(d); j += step {
			key := keyBW(d[j:], mask, mult)
			link := &head[key]
			for *link != 0 {
				ref := *link
				a := &refs[ref]
				id := a.id
				if seen[id] != stamp {
					w := b.words[id-1]
					start := j - int(a.offset)
					end := start + len(w)
					work++
					hit := len(w) == 2
					if !hit && start >= 0 && end <= len(d) && d[start] == w[0] && d[end-1] == w[len(w)-1] {
						work += len(w) >> 4
						hit = bytes.Equal(d[start:end], w)
					}
					if work > 2*j+256 {
						// Replaying this file is safe because marks are idempotent.
						b.trieBW(files, ids, f)
						return
					}
					if !hit {
						link = &a.next
						continue
					}
					b.markBW(row, id)
					seen[id] = stamp
					left--
					if left == 0 {
						break search
					}
				}
				// Retire other anchors of a matched word lazily.
				*link = a.next
				a.next, removed = removed, ref
			}
		}
		for removed != 0 {
			a := &refs[removed]
			removed, a.next, head[a.key] = a.next, head[a.key], removed
		}
	}
}

// Aho-Corasick bounds the cost of repetitive data and skewed buckets.
// At most 4095 branching nodes require a full table. All other nodes
// use their single child link directly.
type nodeBW struct {
	table                        *[256]int32
	child, sibling, fail, output int32
	word, seen                   uint16
	label                        byte
}

func edgeBW(t []nodeBW, s int32, c byte) int32 {
	if tab := t[s].table; tab != nil {
		return tab[c]
	}
	if u := t[s].child; u != 0 && t[u].label == c {
		return u
	}
	return 0
}

func followBW(t []nodeBW, s int32, c byte) int32 {
	for {
		if u := edgeBW(t, s, c); u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func (b *batchBW) trieBW(files [][]byte, ids []uint16, first int) {
	size := 1
	for _, id := range ids {
		size += len(b.words[id-1])
	}
	t := make([]nodeBW, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range b.words[id-1] {
			u := edgeBW(t, s, c)
			if u == 0 {
				u = int32(len(t))
				prev := t[s].child
				t = append(t, nodeBW{label: c, sibling: prev})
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
				f := followBW(t, t[s].fail, t[u].label)
				t[u].fail = f
				if t[f].word == 0 {
					f = t[f].output
				}
				t[u].output = f
			}
		}
	}
	for i := first; i < len(files); i++ {
		row := b.out[i*b.stride:]
		stamp, left := uint16(i+1), len(ids)
		var s int32
		for _, c := range files[i] {
			s = followBW(t, s, c)
			u := s
			if t[u].word == 0 {
				u = t[u].output
			}
			// A previously emitted terminal has already emitted its suffixes.
			for u != 0 && t[u].seen != stamp {
				b.markBW(row, t[u].word)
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
