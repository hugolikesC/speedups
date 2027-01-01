package main

import "bytes"

// A word number is its position plus one. Equal words share a search.
func markCR(row []uint64, dup []uint16, id uint16) {
	for ; id != 0; id = dup[id] {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

// Scan positions divisible by step. For a match beginning at b, the
// probe chosen from offsets congruent to -b modulo step must be visited.
type probeCR struct{ key, offset, id, next uint16 }

func keyCR(d []byte, i, width int) uint16 {
	// Keep pairs exact. Fold triples into the same space and verify
	// every candidate against its whole word.
	k := uint16(d[i]) | uint16(d[i+1])<<8
	if width == 3 {
		k ^= uint16(d[i+2]) * 0x9e37
	}
	return k
}

func indexCR(files, words [][]byte, ids []uint16, total, width, step int) ([]uint16, []probeCR, int) {
	// At most 32768 sampled windows plus 6*4096 selected probes fit
	// in uint16 even if every key collides. Never sample across files.
	table := make([]uint16, 1<<16)
	hop, pos, samples := (1+total/32768)|1, 0, 0
	for _, d := range files {
		limit := len(d) - width + 1
		if limit <= 0 {
			continue
		}
		for pos < limit {
			table[keyCR(d, pos, width)]++
			samples++
			pos += hop
		}
		pos -= limit
	}

	probes := make([]probeCR, 1, 1+len(ids)*step)
	for {
		pressure := 0
		for _, id := range ids {
			w := words[id-1]
			for r := 0; r < step; r++ {
				at, best := r, keyCR(w, r, width)
				for j := r + step; j <= len(w)-width && table[best] != 0; j += step {
					k := keyCR(w, j, width)
					if table[k] < table[best] {
						at, best = j, k
					}
				}
				pressure += int(table[best])
				table[best]++ // Spread ties across buckets.
				probes = append(probes, probeCR{key: best, offset: uint16(at), id: id})
			}
		}
		// Discount a skipped position against 1/16 of a candidate
		// check. If common fragments dominate, halve the stride to
		// give each residue more offsets. At most three passes.
		if step == 1 || pressure <= samples*(step-1)/16 {
			break
		}
		for _, p := range probes[1:] {
			table[p.key]--
		}
		probes = probes[:1]
		step /= 2
	}
	clear(table)
	for i := 1; i < len(probes); i++ {
		p := &probes[i]
		p.next, table[p.key] = table[p.key], uint16(i)
	}
	return table, probes, step
}

func scanCR(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, stride*len(files))
	total, longest := 0, 0
	if len(words) > 12 {
		for _, d := range files {
			total, longest = total+len(d), max(longest, len(d))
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

	dup := make([]uint16, len(words)+1)
	known := make(map[string]uint16, len(words))
	ids := make([]uint16, 0, len(words))
	var single [256]uint16
	var counts [8]int
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := known[string(w)]; first != 0 {
			dup[id], dup[first] = dup[first], id
			continue
		}
		known[string(w)] = id
		if len(w) < len(counts) {
			counts[len(w)]++
		}
		if len(w) == 1 {
			single[w[0]] = id
		} else {
			ids = append(ids, id)
		}
	}

	// On longer documents a few direct searches can buy a larger
	// stride for every other word. Keep pairs if many words need them.
	budget := min(3, len(ids)/24, total/(512*len(files)))
	cut := 2
	for cut < len(counts) && counts[cut] <= budget {
		budget -= counts[cut]
		cut++
	}
	var direct []uint16
	if counts[1] <= 4 {
		for _, id := range single {
			if id != 0 {
				direct = append(direct, id)
			}
		}
	} else {
		var seen [256]uint16
		for i, d := range files {
			left, stamp := counts[1], uint16(i+1)
			for _, c := range d {
				if id := single[c]; id != 0 && seen[c] != stamp {
					markCR(out[i*stride:], dup, id)
					seen[c], left = stamp, left-1
					if left == 0 {
						break
					}
				}
			}
		}
	}
	kept := ids[:0]
	shortest := longest
	for _, id := range ids {
		n := len(words[id-1])
		if n < cut || len(ids) <= 12 {
			direct = append(direct, id)
		} else {
			kept = append(kept, id)
			shortest = min(shortest, n)
		}
	}
	for _, id := range direct {
		w := words[id-1]
		for i, d := range files {
			if len(d) >= len(w) && bytes.Contains(d, w) {
				markCR(out[i*stride:], dup, id)
			}
		}
	}
	ids = kept
	if len(ids) == 0 {
		return out
	}
	width := min(3, cut)
	head, probes, step := indexCR(files, words, ids, total, width, cut-width+1)
	seen := make([]uint16, len(dup))
	for i, d := range files {
		if len(d) < shortest {
			continue
		}
		row, stamp := out[i*stride:], uint16(i+1)
		work, left := 0, len(ids)
		var removed uint16
		for j := 0; j <= len(d)-width; j += step {
			k := keyCR(d, j, width)
			if head[k] == 0 {
				continue
			}
			link := &head[k]
			for *link != 0 {
				index := *link
				p := &probes[index]
				if seen[p.id] != stamp {
					w := words[p.id-1]
					start := j - int(p.offset)
					end := start + len(w)
					work++
					ok := false
					if start >= 0 && end <= len(d) && d[start] == w[0] && d[end-1] == w[len(w)-1] {
						work += len(w) >> 4
						ok = bytes.Equal(d[start:end], w)
					}
					// Replaying the current row is safe because marks use OR.
					if work > 2*j+256 {
						fallbackCR(files[i:], words, ids, dup, row, stride)
						return out
					}
					if !ok {
						link = &p.next
						continue
					}
					markCR(row, dup, p.id)
					seen[p.id], left = stamp, left-1
				}
				// Unlink successful probes lazily, including other
				// alignments of a word found earlier in this file.
				*link = p.next
				p.next, removed = removed, index
			}
			if left == 0 {
				break
			}
		}
		for removed != 0 {
			p := &probes[removed]
			removed, p.next, head[p.key] = p.next, head[p.key], removed
		}
	}
	return out
}

// One-way fallback to Aho-Corasick for adversarial probe buckets.
// Only branching trie nodes need full tables, at most 4095 KiB.
// hit names the longest terminal suffix, including the node itself.
type nodeCR struct {
	table                *[256]int32
	child, sibling, fail int32
	hit                  uint16
	label                byte
}

func edgeCR(t []nodeCR, s int32, c byte) int32 {
	if tab := t[s].table; tab != nil {
		return tab[c]
	}
	if u := t[s].child; u != 0 && t[u].label == c {
		return u
	}
	return 0
}

func followCR(t []nodeCR, s int32, c byte) int32 {
	for {
		u := edgeCR(t, s, c)
		if u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func fallbackCR(files, words [][]byte, ids, dup []uint16, out []uint64, stride int) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := make([]nodeCR, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := edgeCR(t, s, c)
			if u == 0 {
				prev := t[s].child
				u = int32(len(t))
				t = append(t, nodeCR{label: c, sibling: prev})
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
		t[s].hit = id
	}

	suffix := make([]uint16, len(dup))
	queue := make([]int32, 1, len(t))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := t[s].child; u != 0; u = t[u].sibling {
			queue = append(queue, u)
			if s != 0 {
				f := followCR(t, t[s].fail, t[u].label)
				t[u].fail = f
				if id := t[u].hit; id != 0 {
					suffix[id] = t[f].hit
				} else {
					t[u].hit = t[f].hit
				}
			}
		}
	}
	seen := make([]uint16, len(dup))
	for i, d := range files {
		row, stamp := out[i*stride:], uint16(i+1)
		left := len(ids)
		var s int32
		for _, c := range d {
			s = followCR(t, s, c)
			// The first visit also emits every unseen proper suffix.
			for id := t[s].hit; id != 0 && seen[id] != stamp; id = suffix[id] {
				markCR(row, dup, id)
				seen[id] = stamp
				left--
			}
			if left == 0 {
				break
			}
		}
	}
}
