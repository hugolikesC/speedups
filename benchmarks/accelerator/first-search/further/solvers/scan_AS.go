package main

import "bytes"

// Positive links name one-based query positions. Equal literals have one
// representative, with a separate chain for the remaining output bits.
type entryAS struct {
	next, same int16
	pair, end  uint16
}

type batchAS struct {
	words   [][]byte
	entries []entryAS
	out     []uint64
	stride  int
}

func (b *batchAS) markAS(row []uint64, id int16) {
	for ; id != 0; id = b.entries[id].same {
		j := id - 1
		row[j>>6] |= uint64(1) << uint(j&63)
	}
}

func (b *batchAS) directAS(files [][]byte, ids []int16) {
	for i, d := range files {
		for _, id := range ids {
			if bytes.Contains(d, b.words[id-1]) {
				b.markAS(b.out[i*b.stride:], id)
			}
		}
	}
}

// A few singles can use the native byte search. For many, record only
// the first occurrence of each requested byte in each document.
func (b *batchAS) singlesAS(files [][]byte, ids []int16) {
	if len(ids) <= 5 {
		b.directAS(files, ids)
		return
	}
	var lookup [256]int16
	var seen [256]uint16
	for _, id := range ids {
		lookup[b.words[id-1][0]] = id
	}
	for i, d := range files {
		left, stamp := len(ids), uint16(i+1)
		for _, c := range d {
			if id := lookup[c]; id != 0 && seen[c] != stamp {
				b.markAS(b.out[i*b.stride:], id)
				seen[c] = stamp
				left--
				if left == 0 {
					break
				}
			}
		}
	}
}

func pairAS(d []byte, j int) uint16 {
	return uint16(d[j-1]) | uint16(d[j])<<8
}

// A candidate ends its anchor pair at offset p >= span. If this anchor
// could match h bytes after our cursor, 0 < h < span, the pair under the
// cursor must be the one ending at p-h. Store the smallest possible h
// minus span, so unused cells already encode a full jump. Each bucket's
// final nonpositive link retains this shift even when the head is removed.
func (b *batchAS) planAS(files [][]byte, ids []int16, longs, span, total int, tab *[65536]int16) int {
	var freq [65536]uint16
	samples, step := 0, (total+8191)/8192
	// Sample at most 8192 pairs, carrying the spacing across file boundaries.
	j := 1
	for _, d := range files {
		for ; j < len(d); j += step {
			freq[pairAS(d, j)]++
			samples++
		}
		j -= max(0, len(d)-1)
	}

	if span > 1 {
		// Price shorter jumps and bucket probes using sampled frequencies.
		// If common pairs would defeat skipping, use unrestricted anchors.
		budget := (span - 4) * samples
		for _, id := range ids[:longs] {
			w := b.words[id-1]
			best, pos := 1<<30, 0
			for j := len(w) - 1; j >= span && best != 0; j-- {
				cost := 8*int(freq[pairAS(w, j)]) + 2*int(freq[pairAS(w, j-1)]) + int(freq[pairAS(w, j-2)])
				if cost < best {
					best, pos = cost, j
				}
			}
			b.entries[id].end = uint16(pos)
			budget -= 2 * int(freq[pairAS(w, pos)])
			for h := 1; h < span; h++ {
				key := pairAS(w, pos-h)
				delta := int16(h - span)
				if delta < tab[key] {
					budget -= int(tab[key]-delta) * int(freq[key])
					tab[key] = delta
				}
			}
			if budget < 0 {
				clear(tab[:])
				span = 1
				break
			}
		}
		if span > 1 {
			ids = ids[:longs]
		}
	}
	for _, id := range ids {
		e := &b.entries[id]
		w := b.words[id-1]
		if span == 1 {
			key := pairAS(w, 1)
			e.end = 1
			for j := 2; j < len(w) && freq[key] != 0; j++ {
				k := pairAS(w, j)
				if freq[k] < freq[key] {
					key, e.end = k, uint16(j)
				}
			}
			freq[key]++
		}
		e.pair = pairAS(w, int(e.end))
		e.next, tab[e.pair] = tab[e.pair], id
	}
	return span
}

func scanAS(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, stride*len(files))
	total, longest := 0, 0
	if len(words) > 8 {
		for _, d := range files {
			total, longest = total+len(d), max(longest, len(d))
		}
	}
	if len(words) <= 8 || int64(total)*int64(len(words)) <= 192<<10 {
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

	b := batchAS{words, make([]entryAS, len(words)+1), out, stride}
	known := make(map[string]int16, len(words))
	ids := make([]int16, 0, len(words))
	var singles []int16
	longs, span := 0, 64
	for i, w := range words {
		if len(w) > longest {
			continue
		}
		id := int16(i + 1)
		if first := known[string(w)]; first != 0 {
			b.entries[id].same, b.entries[first].same = b.entries[first].same, id
			continue
		}
		known[string(w)] = id
		if len(w) == 1 {
			singles = append(singles, id)
			continue
		}
		// Partition the representatives in place, long literals first.
		ids = append(ids, id)
		if len(w) >= 6 {
			ids[longs], ids[len(ids)-1] = id, ids[longs]
			longs++
			span = min(span, len(w)-1)
		}
	}
	if len(singles) > 0 {
		b.singlesAS(files, singles)
	}
	if len(ids) <= 8 {
		b.directAS(files, ids)
		return out
	}

	// Keep up to two short literals out of a profitable long-word scan.
	// Otherwise scan every pair once for all multi-byte lengths together.
	if len(ids)-longs > 2 {
		span = 1
	}
	tab := new([65536]int16)
	span = b.planAS(files, ids, longs, span, total, tab)
	if span > 1 {
		if longs < len(ids) {
			b.directAS(files, ids[longs:])
		}
		ids = ids[:longs]
	}

	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		left, work := len(ids), 0
		var removed int16
		for j := span; j < len(d) && left != 0; {
			link := &tab[pairAS(d, j)]
			if *link == 0 {
				j += span
				continue
			}
			for *link > 0 {
				id := *link
				e := &b.entries[id]
				w := words[id-1]
				start := j - int(e.end)
				end := start + len(w)
				work++
				hit := len(w) == 2
				if !hit && start >= 0 && end <= len(d) && d[start] == w[0] && d[end-1] == w[len(w)-1] {
					work += len(w) >> 4
					// With three bytes the pair and the endpoints cover the word.
					hit = len(w) == 3 || bytes.Equal(d[start:end], w)
				}
				if work > 2*j+512 {
					// Replay the current document too. Already written bits
					// are idempotent, and the trie needs no bucket links.
					b.replayAS(files[i:], i, ids)
					return out
				}
				if hit {
					b.markAS(row, id)
					left--
					*link, e.next, removed = e.next, removed, id
				} else {
					link = &e.next
				}
			}
			j += span + int(*link)
		}
		for removed != 0 {
			e := &b.entries[removed]
			removed, e.next, tab[e.pair] = e.next, tab[e.pair], removed
		}
	}
	return out
}

// Aho-Corasick fallback uses at most 262145 nodes and one queue entry
// per node. Only branching states need tables, at most 4095 for 4096
// distinct words. Together these structures take under 14 MiB.
type nodeAS struct {
	branches                       *[256]int32
	child, sibling, fail, terminal int32
	word                           int16
	seen                           uint16
	label                          byte
}

func edgeAS(t []nodeAS, s int32, c byte) int32 {
	if table := t[s].branches; table != nil {
		return table[c]
	}
	if u := t[s].child; u != 0 && t[u].label == c {
		return u
	}
	return 0
}

func followAS(t []nodeAS, s int32, c byte) int32 {
	for {
		u := edgeAS(t, s, c)
		if s == 0 || u != 0 {
			return u
		}
		s = t[s].fail
	}
}

func (b *batchAS) replayAS(files [][]byte, base int, ids []int16) {
	size := 1
	for _, id := range ids {
		size += len(b.words[id-1])
	}
	t := make([]nodeAS, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range b.words[id-1] {
			u := edgeAS(t, s, c)
			if u == 0 {
				u = int32(len(t))
				old := t[s].child
				t = append(t, nodeAS{label: c, sibling: old})
				if old != 0 {
					if t[s].branches == nil {
						t[s].branches = new([256]int32)
						t[s].branches[t[old].label] = old
					}
					t[s].branches[c] = u
				}
				t[s].child = u
			}
			s = u
		}
		t[s].word, t[s].terminal = id, s
	}

	// terminal is the longest matching suffix including the state itself.
	queue := make([]int32, 1, len(t))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := t[s].child; u != 0; u = t[u].sibling {
			queue = append(queue, u)
			if s != 0 {
				t[u].fail = followAS(t, t[s].fail, t[u].label)
			}
			if t[u].word == 0 {
				t[u].terminal = t[t[u].fail].terminal
			}
		}
	}
	for i, d := range files {
		row := b.out[(base+i)*b.stride:]
		stamp := uint16(i + 1)
		left := len(ids)
		var s int32
		for _, c := range d {
			s = followAS(t, s, c)
			// A terminal visited in this file already reported its suffixes.
			for u := t[s].terminal; u != 0 && t[u].seen != stamp; u = t[t[u].fail].terminal {
				b.markAS(row, t[u].word)
				t[u].seen = stamp
				left--
			}
			if left == 0 {
				break
			}
		}
	}
}
