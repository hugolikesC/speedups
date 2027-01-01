package main

import "bytes"

// A word has one representative, followed by a list of equal words.
// Indices start at one so a zero link always ends a list.
func markCO(row []uint64, same []uint16, id uint16) {
	for ; id != 0; id = same[id] {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

// Read a little-endian window of two to four bytes, including short
// windows flush with the end of the document. Never read across files.
func windowCO(s []byte, mask uint32) uint32 {
	if len(s) >= 4 {
		return (uint32(s[0]) | uint32(s[1])<<8 | uint32(s[2])<<16 | uint32(s[3])<<24) & mask
	}
	v := uint32(s[0]) | uint32(s[1])<<8
	if len(s) == 3 {
		v |= uint32(s[2]) << 16
	}
	return v & mask
}

// The high half is a permutation for two-byte windows. For wider
// windows the bucket is only a filter. Each entry keeps the full window.
func bucketCO(v uint32) uint16 { return uint16((v * 0x9e370001) >> 16) }

// Prefer changes of case, mixed digits and letters, and punctuation
// between other bytes. No alphabet-specific word frequencies are needed.
func rankCO(s []byte, tag uint32, id uint16) int {
	score, prev := 0, 0
	for i, b := range s {
		kind := 0
		switch {
		case b >= 'a' && b <= 'z':
			kind = 1
		case b >= 'A' && b <= 'Z':
			kind = 2
			score++
			if prev == 1 {
				score += 4
			}
		case b >= '0' && b <= '9':
			kind = 3
		case b <= ' ':
			score -= 4
		case b < 127:
			kind = 4
			if i != 0 && i+1 < len(s) {
				score += 2
			}
		default:
			kind = 5
		}
		if kind != prev && kind != 0 && prev != 0 {
			score += 2
		}
		if i != 0 && b == s[i-1] {
			score -= 3
		}
		prev = kind
	}
	// Spread ties among shared prefixes and suffixes of different words.
	return score*8 + int(((tag^uint32(id))*0x9e3779b1)>>29)
}

type probeCO struct {
	tag                    uint32
	id, offset, next, load uint16
}

func searchCO(files, words [][]byte, ids, same []uint16, stride, minLen int, out []uint64) {
	// Widths 2, 3, 3, 4, ... allow a two-byte stride from length four.
	width := min(4, (minLen+3)/2)
	step := minLen - width + 1
	mask := ^uint32(0) >> uint(8*(4-width))
	head := make([]uint16, 1<<16)
	probes := make([]probeCO, 1, len(ids)*step+1)
	// For a match starting at p, exactly one residue r has p+r divisible
	// by step. The selected window for that residue must be visited.
	for _, id := range ids {
		w := words[id-1]
		for r := 0; r < step; r++ {
			best := -1 << 30
			var pick probeCO
			for j := r; j+width <= len(w); j += step {
				tag := windowCO(w[j:], mask)
				next := head[bucketCO(tag)]
				// Penalize crowded buckets using only the current word set.
				load := probes[next].load
				score := rankCO(w[j:j+width], tag, id) - 48*int(load)
				if score > best {
					pick = probeCO{tag, id, uint16(j), next, load + 1}
					best = score
				}
			}
			head[bucketCO(pick.tag)] = uint16(len(probes))
			probes = append(probes, pick)
		}
	}

	seen := make([]uint16, len(same))
	for i, data := range files {
		if len(data) < minLen {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		stamp := uint16(i + 1)
		left, work := len(ids), 0
		var removed uint16
		for pos := 0; pos <= len(data)-width && left != 0; pos += step {
			tag := windowCO(data[pos:], mask)
			link := &head[bucketCO(tag)]
			for *link != 0 {
				index := *link
				p := &probes[index]
				work++
				if work > 2*pos+256 {
					// Replay this document with fresh terminal stamps.
					// Rewriting a true output bit is harmless.
					replayCO(files[i:], words, ids, same, stride, out[i*stride:])
					return
				}
				if seen[p.id] != stamp {
					w := words[p.id-1]
					start := pos - int(p.offset)
					end := start + len(w)
					if tag != p.tag || start < 0 || end > len(data) || data[start] != w[0] || data[end-1] != w[len(w)-1] {
						link = &p.next
						continue
					}
					work += len(w) >> 4
					if len(w) > width && !bytes.Equal(data[start:end], w) {
						link = &p.next
						continue
					}
					markCO(row, same, p.id)
					seen[p.id], left = stamp, left-1
				}
				// Other alignments of a hit retire lazily on first use.
				*link = p.next
				p.next, removed = removed, index
			}
		}
		for removed != 0 {
			p := &probes[removed]
			key := bucketCO(p.tag)
			removed, p.next, head[key] = p.next, head[key], removed
		}
	}
}

func scanCO(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	// A fixed bucket table plus work per word byte sets the direct-search cutoff.
	size, longest, setup := 0, 0, 192<<10
	if len(words) > 12 {
		for _, data := range files {
			size += len(data)
			longest = max(longest, len(data))
		}
		for _, w := range words {
			setup += 32 * len(w)
		}
	}
	if len(words) <= 12 || int64(size)*int64(len(words)) <= int64(setup) {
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
	var counts [10]int
	ids := make([]uint16, 0, len(words))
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
		counts[min(len(w), 9)]++
		ids = append(ids, id)
	}
	// Do not let one or two unusually short words force a shorter
	// stride on the whole set. The native search handles those directly.
	cut, spare := 2, 2
	for cut < 9 && counts[cut] <= spare {
		spare -= counts[cut]
		cut++
	}
	var direct []uint16
	var single, stamps [256]uint16
	ones := 0
	long := ids[:0]
	for _, id := range ids {
		w := words[id-1]
		switch {
		case len(w) == 1 && counts[1] > 4:
			single[w[0]] = id
			ones++
		case len(ids)-counts[1] <= 12 || len(w) < cut:
			direct = append(direct, id)
		default:
			long = append(long, id)
		}
	}
	if len(direct) > 0 || ones > 0 {
		for i, d := range files {
			row := out[i*stride : (i+1)*stride]
			for _, id := range direct {
				if bytes.Contains(d, words[id-1]) {
					markCO(row, same, id)
				}
			}
			if ones != 0 {
				left, stamp := ones, uint16(i+1)
				for _, c := range d {
					if id := single[c]; id != 0 && stamps[c] != stamp {
						markCO(row, same, id)
						stamps[c], left = stamp, left-1
						if left == 0 {
							break
						}
					}
				}
			}
		}
	}
	if len(long) != 0 {
		searchCO(files, words, long, same, stride, cut, out)
	}
	return out
}

// Only forks need a transition array. With at most 4096 words there
// are fewer than 4096 forks, even for a trie of 262145 states.
type stateCO struct {
	fork                         *[256]int32
	child, sibling, fail, suffix int32
	word, seen                   uint16
	label                        byte
}

func (s *stateCO) edgeCO(nodes []stateCO, c byte) int32 {
	if s.fork != nil {
		return s.fork[c]
	}
	if s.child != 0 && nodes[s.child].label == c {
		return s.child
	}
	return 0
}

func followCO(nodes []stateCO, s int32, c byte) int32 {
	for {
		to := nodes[s].edgeCO(nodes, c)
		if to != 0 || s == 0 {
			return to
		}
		s = nodes[s].fail
	}
}

// Aho-Corasick bounds the cost of persistent false positives. Use
// fresh state for each document and visit each terminal at most once.
func replayCO(files, words [][]byte, ids, same []uint16, stride int, out []uint64) {
	limit := 1
	for _, id := range ids {
		limit += len(words[id-1])
	}
	nodes := make([]stateCO, 1, limit)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			if next := nodes[s].edgeCO(nodes, c); next != 0 {
				s = next
				continue
			}
			next := int32(len(nodes))
			p := &nodes[s]
			if old := p.child; old != 0 {
				if p.fork == nil {
					p.fork = new([256]int32)
					p.fork[nodes[old].label] = old
				}
				p.fork[c] = next
			}
			nodes = append(nodes, stateCO{label: c, sibling: p.child})
			nodes[s].child = next
			s = next
		}
		nodes[s].word = id
	}

	queue := make([]int32, 1, len(nodes))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := nodes[s].child; u != 0; u = nodes[u].sibling {
			queue = append(queue, u)
			if s == 0 {
				continue
			}
			f := followCO(nodes, nodes[s].fail, nodes[u].label)
			nodes[u].fail = f
			if nodes[f].word == 0 {
				f = nodes[f].suffix
			}
			nodes[u].suffix = f
		}
	}
	for i, d := range files {
		var s int32
		stamp, left := uint16(i+1), len(ids)
		for _, c := range d {
			s = followCO(nodes, s, c)
			t := s
			if nodes[t].word == 0 {
				t = nodes[t].suffix
			}
			// A seen terminal implies that all its suffixes were emitted.
			for t != 0 && nodes[t].seen != stamp {
				nodes[t].seen = stamp
				markCO(out[i*stride:], same, nodes[t].word)
				left--
				t = nodes[t].suffix
			}
			if left == 0 {
				break
			}
		}
	}
}
