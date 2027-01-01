package main

import "bytes"

// IDs start at one. Search equal words once and emit every requested bit.
func markAA(row []uint64, same []uint16, id uint16) {
	for ; id != 0; id = same[id] {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

func pairAA(a, b byte) uint16 { return uint16(a) | uint16(b)<<8 }

type probeAA struct {
	home               *uint16
	word, offset, next uint16
}

const branchAA = 1 << 15

type gateAA struct {
	shift int
	head  [256]uint16
}

// For a busy pair find one additional byte that separates many candidates.
// It must lie inside every word relative to that word's selected pair. Thus a
// common prefix can dispatch on a later byte, a suffix on an earlier byte.
func divideAA(head *uint16, probes []probeAA, words [][]byte, gates []*gateAA) []*gateAA {
	left, right, count := 1024, 1024, 0
	for id := *head; id != 0; id = probes[id].next {
		p := &probes[id]
		left = min(left, int(p.offset))
		right = min(right, len(words[p.word-1])-int(p.offset))
		count++
	}
	var seen [256]uint16
	best, shift := 1, 0
	for s := -left; s < right && best < count; s++ {
		if s == 0 || s == 1 {
			continue
		}
		distinct, stamp := 0, uint16(s+left+1)
		for id := *head; id != 0; id = probes[id].next {
			p := &probes[id]
			c := words[p.word-1][int(p.offset)+s]
			if seen[c] != stamp {
				seen[c] = stamp
				distinct++
			}
		}
		if distinct > best {
			best, shift = distinct, s
		}
	}
	if best == 1 {
		return gates
	}
	g := &gateAA{shift: shift}
	for id := *head; id != 0; {
		p := &probes[id]
		c := words[p.word-1][int(p.offset)+shift]
		p.home = &g.head[c]
		id, p.next, g.head[c] = p.next, g.head[c], id
	}
	*head = branchAA | uint16(len(gates))
	return append(gates, g)
}

func scanAA(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, stride*len(files))
	total, longest := 0, 0
	for _, d := range files {
		total += len(d)
		longest = max(longest, len(d))
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for i, d := range files {
			if len(d) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(d, w) {
					out[i*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}

	same := make([]uint16, len(words)+1)
	seen := make([]uint16, len(same))
	ids := make([]uint16, 0, len(words))
	known := make(map[string]uint16, len(words))
	var lookup [256]uint16
	var singles, direct []uint16
	step := 4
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
			lookup[w[0]] = id
			singles = append(singles, id)
		} else if len(w) == 2 {
			direct = append(direct, id)
		} else {
			ids = append(ids, id)
			if len(w) < 9 { // Allow two pair choices per residue at step four.
				step = 2
			}
		}
	}
	// A few short outliers need not force a bytewise scan for all words.
	if len(direct) > 2 {
		step, ids, direct = 1, append(ids, direct...), nil
	}
	if len(ids) <= 12 {
		direct, ids = append(direct, ids...), nil
	}
	if len(singles) <= 4 {
		direct = append(direct, singles...)
	} else {
		for i, d := range files {
			stamp, left := uint16(i+1), len(singles)
			for _, c := range d {
				if id := lookup[c]; id != 0 && seen[id] != stamp {
					seen[id] = stamp
					markAA(out[i*stride:], same, id)
					left--
					if left == 0 {
						break
					}
				}
			}
		}
	}
	for _, id := range direct {
		for i, d := range files {
			if bytes.Contains(d, words[id-1]) {
				markAA(out[i*stride:], same, id)
			}
		}
	}
	if len(ids) == 0 {
		return out
	}

	// Fewer than 32768 samples plus one per file and up to four votes per word.
	score := make([]uint16, 1<<16)
	spacing := 1 + total/32768
	for _, d := range files {
		for j := 0; j+1 < len(d); j += spacing {
			score[pairAA(d[j], d[j+1])]++
		}
	}
	// Choose one rare pair per offset modulo step. For any possible start
	// exactly one chosen pair begins at a position visited by the scan.
	head := new([65536]uint16)
	probes := make([]probeAA, 1, 1+step*len(ids))
	for _, id := range ids {
		w := words[id-1]
		for start := 0; start < step; start++ {
			k, off := pairAA(w[start], w[start+1]), start
			for j := start + step; j+1 < len(w); j += step {
				if alt := pairAA(w[j], w[j+1]); score[alt] < score[k] {
					k, off = alt, j
				}
			}
			score[k]++
			probes = append(probes, probeAA{&head[k], id, uint16(off), head[k]})
			head[k] = uint16(len(probes) - 1)
		}
	}
	var gates []*gateAA
	for j := 1; j < len(probes); j++ {
		p := &probes[j]
		if *p.home != uint16(j) || p.next == 0 {
			continue
		}
		w, off := words[p.word-1], int(p.offset)
		if probes[p.next].next != 0 || score[pairAA(w[off], w[off+1])] >= 32 {
			gates = divideAA(p.home, probes, words, gates)
		}
	}

	for i, d := range files {
		stamp, left, work := uint16(i+1), len(ids), 0
		row := out[i*stride : (i+1)*stride]
		var removed uint16
	scan:
		for j := 0; j+1 < len(d); j += step {
			link := &head[pairAA(d[j], d[j+1])]
			if *link == 0 {
				continue
			}
			if *link >= branchAA {
				g := gates[*link-branchAA]
				at := j + g.shift
				if uint(at) >= uint(len(d)) {
					continue
				}
				link = &g.head[d[at]]
			}
			for *link != 0 {
				id := *link
				p := &probes[id]
				if seen[p.word] != stamp {
					w := words[p.word-1]
					start := j - int(p.offset)
					end := start + len(w)
					work++
					if work > 2*j+384 {
						replayAA(files[i:], words, ids, same, out[i*stride:], stride)
						return out
					}
					if start < 0 || end > len(d) || d[start] != w[0] || d[end-1] != w[len(w)-1] {
						link = &p.next
						continue
					}
					work += len(w) >> 4
					if !bytes.Equal(d[start:end], w) {
						link = &p.next
						continue
					}
					seen[p.word] = stamp
					markAA(row, same, p.word)
					left--
					if left == 0 {
						break scan
					}
				}
				// A hit retires this probe. Its other offsets, if visited,
				// can now retire without testing the word again.
				*link = p.next
				p.next, removed = removed, id
			}
		}
		for removed != 0 {
			p := &probes[removed]
			removed, p.next, *p.home = p.next, *p.home, removed
		}
	}
	return out
}

// Bounded fallback for highly repetitive inputs. The trie has at most
// 256 KiB + 1 nodes and fewer than 4096 branching nodes needing tables.
type nodeAA struct {
	fork                         *[256]int32
	child, sibling, fail, suffix int32
	word, seen                   uint16
	label                        byte
}

func edgeAA(t []nodeAA, s int32, c byte) int32 {
	if f := t[s].fork; f != nil {
		return f[c]
	}
	if u := t[s].child; u != 0 && t[u].label == c {
		return u
	}
	return 0
}

func followAA(t []nodeAA, s int32, c byte) int32 {
	for {
		if u := edgeAA(t, s, c); u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func replayAA(files, words [][]byte, ids, same []uint16, out []uint64, stride int) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := make([]nodeAA, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := edgeAA(t, s, c)
			if u == 0 {
				u = int32(len(t))
				old := t[s].child
				t = append(t, nodeAA{label: c, sibling: old})
				if old != 0 {
					if t[s].fork == nil {
						t[s].fork = new([256]int32)
						t[s].fork[t[old].label] = old
					}
					t[s].fork[c] = u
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
				f := followAA(t, t[s].fail, t[u].label)
				t[u].fail = f
				if t[f].word == 0 {
					f = t[f].suffix
				}
				t[u].suffix = f
			}
		}
	}
	// OR the current file again. A previously emitted suffix certifies
	// that every shorter terminal on its suffix chain was also emitted.
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		stamp, left := uint16(i+1), len(ids)
		var s int32
		for _, c := range d {
			s = followAA(t, s, c)
			u := s
			if t[u].word == 0 {
				u = t[u].suffix
			}
			for u != 0 && t[u].seen != stamp {
				t[u].seen = stamp
				markAA(row, same, t[u].word)
				left--
				u = t[u].suffix
			}
			if left == 0 {
				break
			}
		}
	}
}
