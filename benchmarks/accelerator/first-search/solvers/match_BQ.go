package main

import "bytes"

// A tag identifies a possible anchor, never a confirmed match.
func tagBQ(s []byte, width int) uint16 {
	if width == 2 {
		return uint16(s[0]) | uint16(s[1])<<8
	}
	_ = s[3]
	v := uint32(s[0]) | uint32(s[1])<<8 | uint32(s[2])<<16 | uint32(s[3])<<24
	return uint16((v * 0x9e3779b1) >> 16)
}

type termBQ struct {
	id, offset   int
	tag          uint16
	next         int16
	file, misses uint16
}

func singlesBQ(files, words [][]byte, ids []int, out []uint64, stride int) {
	// Zero means unrequested. Positive stamps record the last file hit.
	var stamp [256]int
	distinct := 0
	for _, id := range ids {
		b := words[id][0]
		if stamp[b] == 0 {
			stamp[b] = -1
			distinct++
		}
	}
	for i, f := range files {
		if len(f) == 0 {
			continue
		}
		left := distinct
		for _, b := range f {
			if stamp[b] != 0 && stamp[b] != i+1 {
				stamp[b] = i + 1
				left--
				if left == 0 {
					break
				}
			}
		}
		for _, id := range ids {
			if stamp[words[id][0]] == i+1 {
				out[i*stride+id/64] |= uint64(1) << (id & 63)
			}
		}
	}
}

func scanBQ(files, words [][]byte, ids []int, out []uint64, stride, width, size int) {
	// Take short runs of adjacent samples across the corpus. Both common
	// tags and tags already chosen by other words get a higher cost.
	// Fewer than 2,056 samples at weight 8 plus up to 4,096 terms
	// fit in int16. The sample can affect work but cannot rule out a hit.
	table := make([]int16, 1<<16)
	gap := size / 256
	pos := 0
	for _, f := range files {
		end := len(f) - width + 1
		if end <= 0 {
			continue
		}
		for pos < end {
			stop := min(end, pos+8)
			for ; pos < stop; pos++ {
				table[tagBQ(f[pos:], width)] += 8
			}
			pos += gap
		}
		pos -= end
	}

	// Choose the rightmost cheapest anchor. Every selected anchor must
	// have at least jump-1 bytes to its left in the corresponding word.
	// Cap the number of preceding tags to keep the shift table sparse.
	jump := min(64, 1+(1<<15)/len(ids))
	shortest := len(words[ids[0]])
	terms := make([]termBQ, len(ids)+1)
	for k, id := range ids {
		w := words[id]
		shortest = min(shortest, len(w))
		at := len(w) - width
		h := tagBQ(w[at:], width)
		best := table[h]
		for j := at - 1; j >= 0 && best > 0; j-- {
			key := tagBQ(w[j:], width)
			if cost := table[key]; cost < best {
				at, h, best = j, key, cost
			}
		}
		table[h]++
		terms[k+1] = termBQ{id: id, offset: at, tag: h}
		jump = min(jump, at+1)
	}

	// A tag d positions before some anchor limits our skip to d, even
	// when a collision occurs. Zero means no constraint. Positive heads
	// link terms and keep the skip code as the last link of the chain.
	clear(table)
	if jump > 1 {
		for i := 1; i < len(terms); i++ {
			t := &terms[i]
			w := words[t.id]
			for d := 1; d < jump; d++ {
				h := tagBQ(w[t.offset-d:], width)
				if table[h] == 0 || table[h] < -int16(d) {
					table[h] = -int16(d)
				}
			}
		}
	}
	for i := 1; i < len(terms); i++ {
		t := &terms[i]
		t.next, table[t.tag] = table[t.tag], int16(i)
	}

	removed := make([]int16, 0, len(ids))
	for i, f := range files {
		if len(f) < shortest {
			continue
		}
		end := len(f) - width
		row := out[i*stride : (i+1)*stride]
		removed = removed[:0]
		for p := jump - 1; p <= end; {
			key := tagBQ(f[p:], width)
			head := table[key]
			if head == 0 {
				p += jump
				continue
			}
			if head < 0 {
				p -= int(head)
				continue
			}
			link := &table[key]
			for *link > 0 {
				index := *link
				t := &terms[index]
				w := words[t.id]
				start := p - t.offset
				found := false
				if len(w) <= len(f) && start+len(w) <= len(f) {
					found = start >= 0 && bytes.Equal(f[start:start+len(w)], w)
					if !found {
						// Bound repeated failed probes if a file looks
						// different from the sample, or many tags collide.
						if t.file != uint16(i+1) {
							t.file, t.misses = uint16(i+1), 0
						}
						t.misses++
						if t.misses < 8 {
							link = &t.next
							continue
						}
						// Earlier starts have already been ruled out.
						found = bytes.Contains(f[max(0, start+1):], w)
					}
				}
				if found {
					row[t.id/64] |= uint64(1) << (t.id & 63)
				}
				// A hit, a definitive miss, or no room for a later start.
				*link = t.next
				removed = append(removed, index)
			}
			if len(removed) == len(ids) {
				break
			}
			// The terminal link still carries the safe shift even if
			// every candidate was removed from this bucket.
			if *link == 0 {
				p += jump
			} else {
				p -= int(*link)
			}
		}
		// Restore only the altered buckets, never a copy of the index.
		for _, index := range removed {
			t := &terms[index]
			t.next, table[t.tag] = table[t.tag], index
		}
	}
}

func matchBQ(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	if len(files) == 0 || len(words) <= 16 {
		for i, f := range files {
			for j, word := range words {
				if bytes.Contains(f, word) {
					out[i] |= uint64(1) << j
				}
			}
		}
		return out
	}
	size, longest := 0, 0
	for _, f := range files {
		size += len(f)
		longest = max(longest, len(f))
	}
	if longest == 0 {
		return out
	}
	// Separate short literals so one short word cannot force a one-byte
	// stride throughout the index of long words.
	var groups [3][]int
	for i, w := range words {
		if len(w) > longest {
			continue
		}
		group := 2
		if len(w) == 1 {
			group = 0
		} else if len(w) < 4 {
			group = 1
		}
		groups[group] = append(groups[group], i)
	}
	for group, ids := range groups {
		if len(ids) == 0 {
			continue
		}
		if len(ids) <= 16 || (size < (1<<20)/len(ids) && len(ids)*len(files) < 16384) {
			for i, f := range files {
				for _, id := range ids {
					if bytes.Contains(f, words[id]) {
						out[i*stride+id/64] |= uint64(1) << (id & 63)
					}
				}
			}
		} else if group == 0 {
			singlesBQ(files, words, ids, out, stride)
		} else {
			scanBQ(files, words, ids, out, stride, 2*group, size)
		}
	}
	return out
}
