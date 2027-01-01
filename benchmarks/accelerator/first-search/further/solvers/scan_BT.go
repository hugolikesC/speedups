package main

import "bytes"

// One-based word numbers link equal terms to all their output positions.
func markBT(row []uint64, same []uint16, id uint16) {
	for ; id != 0; id = same[id] {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

func pairBT(d []byte, j int) uint16 { return uint16(d[j])<<8 | uint16(d[j+1]) }

type probeBT struct {
	next, id, key, offset, guard, want uint16
}

type planBT struct {
	offset      [4]uint16
	first, last uint16
}

// At stride k, every occurrence covers a sampled pair in each complete
// group of k consecutive pairs. Pick one pair per offset residue mod k.
// Exactly one selected pair then lands on our scan grid, wherever the word starts.
func indexBT(files, words [][]byte, ids []uint16, total int) (int, []uint16, []probeBT) {
	score := make([]uint32, 65536)
	period := 16 * max(2, total>>15)
	var samples int64
	for _, d := range files {
		for base := 0; base+1 < len(d); base += period {
			end := min(base+16, len(d)-1)
			for j := base; j < end; j++ {
				score[pairBT(d, j)] += 16
			}
			samples += int64(end - base)
		}
	}

	plans := make([]planBT, len(ids))
	limit := 4
	// Weigh a candidate check as eight scan steps. The low four score bits
	// let competing anchors break ties before counting as another sample.
	one, two, four := samples, samples, samples
	for i, id := range ids {
		w := words[id-1]
		last := len(w) - 2
		limit = min(limit, last+1)
		p := &plans[i]
		price := [4]uint32{1 << 30, 1 << 30, 1 << 30, 1 << 30}
		var left, right uint32 = 1 << 30, 1 << 30
		for j := last; j >= 0; j-- {
			v := score[pairBT(w, j)]
			r := j & 3
			if v < price[r] {
				price[r], p.offset[r] = v, uint16(j)
			}
			// Also retain a rare pair from each end for a distant second test.
			if j <= last/4 && v < left {
				left, p.first = v, uint16(j)
			}
			if last-j <= last/4 && v < right {
				right, p.last = v, uint16(j)
			}
		}
		// Keep the cheapest even and odd offsets in the first two slots.
		for r := 0; r < 2; r++ {
			if price[r+2] < price[r] {
				price[r], price[r+2] = price[r+2], price[r]
				p.offset[r], p.offset[r+2] = p.offset[r+2], p.offset[r]
			}
		}
		if price[1] < price[0] {
			price[0], price[1] = price[1], price[0]
			p.offset[0], p.offset[1] = p.offset[1], p.offset[0]
		}
		one += int64(price[0]>>4) * 8
		two += (int64(price[0]>>4) + int64(price[1]>>4)) * 8
		for r := 0; r < min(4, last+1); r++ {
			four += int64(price[r]>>4) * 8
			// Spread future choices across tied pairs in common prefixes.
			score[pairBT(w, int(p.offset[r]))]++
		}
	}
	step := 1
	if limit >= 2 && two < 2*one {
		step = 2
	}
	if limit >= 4 && four < min(4*one, 2*two) {
		step = 4
	}

	head := make([]uint16, 65536)
	probes := make([]probeBT, 1, 1+step*len(ids))
	for i, id := range ids {
		w, p := words[id-1], &plans[i]
		for _, offset := range p.offset[:step] {
			key := pairBT(w, int(offset))
			g := p.first
			if int(offset)*2 < len(w)-2 {
				g = p.last
			}
			probes = append(probes, probeBT{head[key], id, key, offset, g, pairBT(w, int(g))})
			head[key] = uint16(len(probes) - 1)
		}
	}
	return step, head, probes
}

func scanBT(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) >> 6
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	for _, d := range files {
		total, longest = total+len(d), max(longest, len(d))
	}
	if len(words) <= 12 || int64(len(words))*int64(total) <= 256<<10 {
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

	same := make([]uint16, len(words)+1)
	known := make(map[string]uint16, len(words))
	ids := make([]uint16, 0, len(words))
	var singles [256]uint16
	ones, pairs := 0, 0
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := known[string(w)]; first != 0 {
			same[id], same[first] = same[first], id
			continue
		}
		known[string(w)] = id
		if len(w) == 1 {
			singles[w[0]], ones = id, ones+1
		} else {
			if len(w) == 2 {
				pairs++
			}
			ids = append(ids, id)
		}
	}

	if ones > 4 {
		var seen [256]uint16
		for i, d := range files {
			stamp, remaining := uint16(i+1), ones
			for _, b := range d {
				if id := singles[b]; id != 0 && seen[b] != stamp {
					markBT(out[i*stride:], same, id)
					seen[b], remaining = stamp, remaining-1
					if remaining == 0 {
						break
					}
				}
			}
		}
	} else if ones != 0 {
		for _, id := range singles {
			if id != 0 {
				ids = append(ids, id)
			}
		}
	}
	// A couple of short terms needn't force every other word to stride one.
	kept := ids[:0]
	for _, id := range ids {
		w := words[id-1]
		if len(ids) <= 12 || len(w) == 1 || len(w) == 2 && pairs <= 2 {
			for i, d := range files {
				if bytes.Contains(d, w) {
					markBT(out[i*stride:], same, id)
				}
			}
		} else {
			kept = append(kept, id)
		}
	}
	ids = kept
	if len(ids) == 0 {
		return out
	}

	step, head, probes := indexBT(files, words, ids, total)
	seen := make([]uint16, len(words)+1)
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		stamp := uint16(i + 1)
		work, left := 0, len(ids)
		var removed uint16
	scan:
		for pos := step - 1; pos+1 < len(d); pos += step {
			link := &head[pairBT(d, pos)]
			for *link != 0 {
				at := *link
				p := &probes[at]
				id := p.id
				if seen[id] != stamp {
					w := words[id-1]
					start := pos - int(p.offset)
					end := start + len(w)
					work++
					hit := len(w) == 2
					if !hit && start >= 0 && end <= len(d) && pairBT(d, start+int(p.guard)) == p.want {
						// For length three, the two pairs cover the whole word.
						work += len(w) >> 4
						hit = len(w) == 3 || bytes.Equal(d[start:end], w)
					}
					if work > 2*pos+512 {
						// Replaying this file can only set already valid bits.
						replayBT(files[i:], words, ids, same, out[i*stride:], stride)
						return out
					}
					if !hit {
						link = &p.next
						continue
					}
					markBT(row, same, id)
					left--
					if left == 0 {
						break scan
					}
					seen[id] = stamp
				}
				// Retire other probes for the same word lazily when reached.
				*link = p.next
				p.next, removed = removed, at
			}
		}
		for removed != 0 {
			p := &probes[removed]
			removed, p.next, head[p.key] = p.next, head[p.key], removed
		}
	}
	return out
}

// Sparse Aho-Corasick bounds the work on repetitive inputs. At most
// len(ids)-1 branching states need a 256-way transition table.
type stateBT struct {
	branch                    *[256]int32
	first, next, fail, output int32
	id, seen                  uint16
	label                     byte
}

func edgeBT(t []stateBT, s int32, b byte) int32 {
	if table := t[s].branch; table != nil {
		return table[b]
	}
	if u := t[s].first; u != 0 && t[u].label == b {
		return u
	}
	return 0
}

func followBT(t []stateBT, s int32, b byte) int32 {
	for {
		u := edgeBT(t, s, b)
		if u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func replayBT(files, words [][]byte, ids, same []uint16, out []uint64, stride int) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := make([]stateBT, 1, size)
	for _, id := range ids {
		var s int32
		for _, b := range words[id-1] {
			u := edgeBT(t, s, b)
			if u == 0 {
				old := t[s].first
				u = int32(len(t))
				t = append(t, stateBT{label: b, next: old})
				if old != 0 {
					if t[s].branch == nil {
						t[s].branch = new([256]int32)
						t[s].branch[t[old].label] = old
					}
					t[s].branch[b] = u
				}
				t[s].first = u
			}
			s = u
		}
		t[s].id = id
	}

	// Build suffix links in breadth-first order, skipping nonterminal suffixes.
	queue := make([]int32, 1, len(t))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := t[s].first; u != 0; u = t[u].next {
			queue = append(queue, u)
			if s != 0 {
				f := followBT(t, t[s].fail, t[u].label)
				t[u].fail = f
				if t[f].id == 0 {
					f = t[f].output
				}
				t[u].output = f
			}
		}
	}

	for i, d := range files {
		stamp, left := uint16(i+1), len(ids)
		var s int32
		for _, b := range d {
			s = followBT(t, s, b)
			u := s
			if t[u].id == 0 {
				u = t[u].output
			}
			// Previously emitted terminals already covered all their suffixes.
			for u != 0 && t[u].seen != stamp {
				markBT(out[i*stride:], same, t[u].id)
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
