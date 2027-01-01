package main

import "bytes"

// Word references are one based. Equal words share a search but keep
// every output position. The bucket link is separate from this chain.
type entryBY struct{ same, next, key, offset uint16 }

func markBY(row []uint64, entries []entryBY, id uint16) {
	for ; id != 0; id = entries[id].same {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

// For costly buckets switch once to Aho-Corasick. Only branching
// states need tables. A trie with at most 4096 leaves has at most
// 4095 branching states, keeping the tables below 4 MiB in total.
type stateBY struct {
	table                        *[256]int32
	child, sibling, fail, output int32
	word, seen                   uint16
	label                        byte
}

func edgeBY(t []stateBY, s int32, c byte) int32 {
	if tab := t[s].table; tab != nil {
		return tab[c]
	}
	if u := t[s].child; u != 0 && t[u].label == c {
		return u
	}
	return 0
}

func followBY(t []stateBY, s int32, c byte) int32 {
	for {
		u := edgeBY(t, s, c)
		if u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func fallbackBY(files, words [][]byte, ids []uint16, entries []entryBY, out []uint64, stride int) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := make([]stateBY, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := edgeBY(t, s, c)
			if u == 0 {
				u = int32(len(t))
				prev := t[s].child
				t = append(t, stateBY{label: c, sibling: prev})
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

	// Each output link jumps directly to a terminal proper suffix.
	queue := make([]int32, 1, len(t))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := t[s].child; u != 0; u = t[u].sibling {
			queue = append(queue, u)
			if s != 0 {
				f := followBY(t, t[s].fail, t[u].label)
				t[u].fail = f
				if t[f].word == 0 {
					f = t[f].output
				}
				t[u].output = f
			}
		}
	}

	for i, data := range files {
		row := out[i*stride : (i+1)*stride]
		stamp := uint16(i + 1)
		left := len(ids)
		var s int32
		for _, c := range data {
			s = followBY(t, s, c)
			u := s
			if t[u].word == 0 {
				u = t[u].output
			}
			// The first visit emits every unseen suffix. A previously
			// visited state therefore ends this walk for the document.
			for u != 0 && t[u].seen != stamp {
				markBY(row, entries, t[u].word)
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

func pairBY(a, b byte) uint16 { return uint16(a)<<8 | uint16(b) }

func matchBY(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, stride*len(files))
	total, longest := 0, 0
	if len(words) > 12 {
		for _, d := range files {
			total, longest = total+len(d), max(longest, len(d))
		}
	}
	// Small batches rarely recover the cost of building a pair index.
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

	entries := make([]entryBY, len(words)+1)
	ids := make([]uint16, 0, len(words))
	known := make(map[string]uint16, len(words))
	var single, seen [256]uint16
	ones := 0
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := known[string(w)]; first != 0 {
			entries[id].same, entries[first].same = entries[first].same, id
			continue
		}
		known[string(w)] = id
		if len(w) == 1 {
			single[w[0]], ones = id, ones+1
		} else {
			ids = append(ids, id)
		}
	}
	if ones != 0 {
		for i, d := range files {
			remain, stamp := ones, uint16(i+1)
			for _, c := range d {
				if id := single[c]; id != 0 && seen[c] != stamp {
					markBY(out[i*stride:], entries, id)
					seen[c], remain = stamp, remain-1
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
					markBY(out[i*stride:], entries, id)
				}
			}
		}
		return out
	}

	// Choose a rare consecutive pair in each word. Sampling changes
	// only the verification order. Incrementing its score spreads ties.
	score := make([]uint32, 1<<16)
	step := 16 * max(1, total>>16)
	for _, d := range files {
		for start := 1; start < len(d); start += step {
			for j := start; j < min(start+16, len(d)); j++ {
				score[pairBY(d[j-1], d[j])]++
			}
		}
	}
	head := make([]uint16, 1<<16)
	for _, id := range ids {
		w := words[id-1]
		key, offset := pairBY(w[0], w[1]), 1
		for j := 2; j < len(w); j++ {
			k := pairBY(w[j-1], w[j])
			if score[k] < score[key] {
				key, offset = k, j
			}
		}
		score[key]++
		e := &entries[id]
		e.key, e.offset, e.next = key, uint16(offset), head[key]
		head[key] = id
	}

	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		// Bound failed probes and long comparisons independently of
		// the quality of the sample. Replaying this row is safe by OR.
		work, left := 0, len(ids)
		var removed uint16
		for j := 1; j < len(d) && left != 0; j++ {
			key := pairBY(d[j-1], d[j])
			link := &head[key]
			for *link != 0 {
				id := *link
				e := &entries[id]
				w := words[id-1]
				start := j - int(e.offset)
				end := start + len(w)
				work++
				match := len(w) == 2
				if !match && start >= 0 && end <= len(d) && d[start] == w[0] && d[end-1] == w[len(w)-1] {
					work += len(w) >> 4
					match = bytes.Equal(d[start:end], w)
				}
				if work > 2*j+256 {
					fallbackBY(files[i:], words, ids, entries, out[i*stride:], stride)
					return out
				}
				if !match {
					link = &e.next
					continue
				}
				markBY(row, entries, id)
				left--
				*link = e.next
				e.next, removed = removed, id
			}
		}
		// Restore only matched representatives, never the full table.
		for removed != 0 {
			e := &entries[removed]
			removed, e.next, head[e.key] = e.next, head[e.key], removed
		}
	}
	return out
}
