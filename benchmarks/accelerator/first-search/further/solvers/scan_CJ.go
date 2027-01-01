package main

import "bytes"

// IDs are one-based. One representative marks all equal terms.
type termCJ struct {
	same, seen uint16
	offset     [4]uint16
}

func markCJ(row []uint64, terms []termCJ, id uint16) {
	for ; id != 0; id = terms[id].same {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

const slotsCJ = 1 << 13

// Keep seven bits of the first byte and mix in all of the second.
// A bucket hit alone never establishes equality, even for a two-byte word.
func slotCJ(a, b byte) uint16 {
	return (uint16(a)<<6 ^ uint16(b)) & (slotsCJ - 1)
}

type probeCJ struct{ key, id, offset, next uint16 }

// With step s, index s consecutive adjacent pairs from each word. Every
// occurrence has exactly one of those pair ends on a multiple of s.
// Estimate the cost of each step from the least frequent window per term.
func planCJ(files, words [][]byte, ids []uint16, terms []termCJ, total int) int {
	var freq [slotsCJ]uint16
	// Sample up to 8192 pairs in short contiguous stretches across files.
	hop := 16 * max(1, (total+8191)/8192)
	pos, samples := 0, 0
	for _, d := range files {
		for pos+1 < len(d) {
			end := min(pos+16, len(d)-1)
			for j := pos; j < end; j++ {
				freq[slotCJ(d[j], d[j+1])]++
			}
			samples += end - pos
			pos += hop
		}
		pos = max(0, pos-len(d))
	}

	var probes, direct [4]int
	for _, id := range ids {
		w := words[id-1]
		limit := min(4, len(w)-1)
		best := [4]int{1 << 20, 1 << 20, 1 << 20, 1 << 20}
		for j := 1; j < len(w); j++ {
			sum := 0
			for s := 0; s < limit && s < j; s++ {
				sum += int(freq[slotCJ(w[j-s-1], w[j-s])])
				if sum < best[s] {
					best[s], terms[id].offset[s] = sum, uint16(j-s)
				}
			}
			if best[limit-1] == 0 {
				break
			}
		}
		for s := 0; s < limit; s++ {
			probes[s] += best[s]
		}
		for s := limit; s < 4; s++ {
			direct[s]++
		}
	}

	// Allow one short outlier to use bytes.Contains. Model its extra scan
	// as half a lookup per byte and each verification as ten lookups.
	step, cost := 1, int64(samples+10*probes[0])
	for s := 2; s <= 4 && direct[s-1] <= 1; s++ {
		c := int64(samples + 10*probes[s-1] + direct[s-1]*s*samples/2)
		if c*int64(step) < cost*int64(s) {
			step, cost = s, c
		}
	}
	return step
}

func searchCJ(files, words [][]byte, ids []uint16, terms []termCJ, step, stride int, out []uint64) {
	var head [slotsCJ]uint16
	nodes := make([]probeCJ, 1, 1+step*len(ids))
	for _, id := range ids {
		w := words[id-1]
		base := int(terms[id].offset[step-1])
		for j := base; j < base+step; j++ {
			k := slotCJ(w[j-1], w[j])
			nodes = append(nodes, probeCJ{k, id, uint16(j), head[k]})
			head[k] = uint16(len(nodes) - 1)
		}
	}
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		stamp := uint16(i + 1)
		var removed uint16
		work, left := 0, len(ids)
	scan:
		for j := step; j < len(d); j += step {
			link := &head[slotCJ(d[j-1], d[j])]
			for *link != 0 {
				index := *link
				p := &nodes[index]
				t := &terms[p.id]
				if t.seen != stamp {
					w := words[p.id-1]
					at := j - int(p.offset)
					end := at + len(w)
					work++
					match := at >= 0 && end <= len(d) && d[at] == w[0] && d[end-1] == w[len(w)-1]
					if match && len(w) > 2 {
						work += len(w) >> 4
						match = bytes.Equal(d[at:end], w)
					}
					if work > 2*j+256 {
						// Replay the current row. Marking an existing bit is harmless.
						trieCJ(files[i:], words, ids, terms, stride, out[i*stride:])
						return
					}
					if !match {
						link = &p.next
						continue
					}
					markCJ(row, terms, p.id)
					t.seen = stamp
					left--
					if left == 0 {
						break scan
					}
				}
				// Unlink each of a matched term's probes only when encountered.
				*link = p.next
				p.next, removed = removed, index
			}
		}
		for removed != 0 {
			p := &nodes[removed]
			removed, p.next, head[p.key] = p.next, head[p.key], removed
		}
	}
}

func scanCJ(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	for _, d := range files {
		total, longest = total+len(d), max(longest, len(d))
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 64<<10 {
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

	terms := make([]termCJ, len(words)+1)
	ids := make([]uint16, 0, len(words))
	var single [256]uint16
	var few [4]uint16
	var bins [1024]uint16
	var large map[string]uint16
	if len(words) > 256 {
		large = make(map[string]uint16, len(words))
	}
	ones := 0
	for i, w := range words {
		n := len(w)
		if n > longest {
			continue
		}
		id := uint16(i + 1)
		var first uint16
		if n == 1 {
			first = single[w[0]]
			if first == 0 {
				if ones < len(few) {
					few[ones] = id
				}
				single[w[0]], ones = id, ones+1
			}
		} else if large != nil {
			first = large[string(w)]
			if first == 0 {
				large[string(w)] = id
			}
		} else {
			// Cheap exact grouping without converting short requests to strings.
			// The first offset is temporary storage until planning starts.
			k := (n*131 + int(w[0])*37 + int(w[n/2])*13 + int(w[n-1])) & 1023
			first = bins[k]
			for first != 0 && !bytes.Equal(w, words[first-1]) {
				first = terms[first].offset[0]
			}
			if first == 0 {
				terms[id].offset[0], bins[k] = bins[k], id
			}
		}
		if first != 0 {
			terms[id].same, terms[first].same = terms[first].same, id
		} else if n > 1 {
			ids = append(ids, id)
		}
	}
	step := 0
	if len(ids) > 12 {
		step = planCJ(files, words, ids, terms, total)
	}
	if ones > len(few) {
		for i, d := range files {
			left, stamp := ones, uint16(i+1)
			for _, b := range d {
				if id := single[b]; id != 0 && terms[id].seen != stamp {
					markCJ(out[i*stride:], terms, id)
					terms[id].seen = stamp
					left--
					if left == 0 {
						break
					}
				}
			}
		}
	} else {
		ids = append(ids, few[:ones]...)
	}
	indexed := ids[:0]
	for _, id := range ids {
		w := words[id-1]
		if step != 0 && len(w) > step {
			indexed = append(indexed, id)
			continue
		}
		for i, d := range files {
			if bytes.Contains(d, w) {
				markCJ(out[i*stride:], terms, id)
			}
		}
	}
	if len(indexed) != 0 {
		searchCJ(files, words, indexed, terms, step, stride, out)
	}
	return out
}

// Aho-Corasick fallback adapted from the supplied implementation. Only
// branching states need 256-way tables, fewer than the number of words.
type stateCJ struct {
	table                        *[256]int32
	child, sibling, fail, output int32
	word, seen                   uint16
	label                        byte
}

func edgeCJ(t []stateCJ, s int32, c byte) int32 {
	if tab := t[s].table; tab != nil {
		return tab[c]
	}
	if u := t[s].child; u != 0 && t[u].label == c {
		return u
	}
	return 0
}

func followCJ(t []stateCJ, s int32, c byte) int32 {
	for {
		if u := edgeCJ(t, s, c); u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func trieCJ(files, words [][]byte, ids []uint16, terms []termCJ, stride int, out []uint64) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := make([]stateCJ, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := edgeCJ(t, s, c)
			if u == 0 {
				prev := t[s].child
				u = int32(len(t))
				t = append(t, stateCJ{label: c, sibling: prev})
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
				f := followCJ(t, t[s].fail, t[u].label)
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
		stamp, left := uint16(i+1), len(ids)
		var s int32
		for _, c := range data {
			s = followCJ(t, s, c)
			u := s
			if t[u].word == 0 {
				u = t[u].output
			}
			// A previously seen terminal has already emitted all its suffixes.
			for u != 0 && t[u].seen != stamp {
				markCJ(row, terms, t[u].word)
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
