package main

import (
	"bytes"
	"math/bits"
)

// IDs start at one. Duplicate terms share one probe and one trie terminal.
type termBD struct {
	duplicate, next uint16
	key, offset     uint16
}

func emitBD(row []uint64, terms []termBD, id uint16) {
	for ; id != 0; id = terms[id].duplicate {
		bit := id - 1
		row[bit>>6] |= uint64(1) << (bit & 63)
	}
}

func pairBD(a, b byte) uint16 { return uint16(a) | uint16(b)<<8 }

type headsBD [1 << 16]uint16

func indexBD(files, words [][]byte, total int, ids []uint16, terms []termBD) *headsBD {
	// Reuse one table for frequency estimates and bucket heads. Sample
	// at most 32768 pairs across all files, leaving room for tie penalties.
	freq := new(headsBD)
	step := 16 * (1 + total/32768)
	pos := 0
	for _, d := range files {
		for ; pos < len(d); pos += step {
			end := min(pos+16, len(d)-1)
			for j := pos; j < end; j++ {
				freq[pairBD(d[j], d[j+1])]++
			}
		}
		pos -= len(d)
	}
	for _, id := range ids {
		w := words[id-1]
		k, at := pairBD(w[0], w[1]), 0
		for j := 1; j < len(w)-1; j++ {
			u := pairBD(w[j], w[j+1])
			if freq[u] < freq[k] {
				k, at = u, j
			}
		}
		freq[k]++
		terms[id].key, terms[id].offset = k, uint16(at)
	}

	clear(freq[:])
	for _, id := range ids {
		e := &terms[id]
		e.next = freq[e.key]
		freq[e.key] = id
	}
	return freq
}

// Each overlapping pair gets a 16-bit lane. One zero test skips four
// positions. Recheck each selected head because an earlier lane may
// have removed a match from the same bucket.
func probeBD(d []byte, row []uint64, words [][]byte, terms []termBD, head *headsBD, left int) bool {
	var removed uint16
	work := 0
	for b := d; len(b) > 1 && left > 0; {
		var lanes uint64
		for len(b) >= 5 {
			lanes = uint64(head[pairBD(b[0], b[1])]) |
				uint64(head[pairBD(b[1], b[2])])<<16 |
				uint64(head[pairBD(b[2], b[3])])<<32 |
				uint64(head[pairBD(b[3], b[4])])<<48
			if lanes != 0 {
				break
			}
			b = b[4:]
		}
		base := len(d) - len(b)
		if lanes != 0 {
			b = b[4:]
		} else {
			// Only the final zero to three positions can remain.
			for j := 0; j < len(b)-1; j++ {
				lanes |= uint64(head[pairBD(b[j], b[j+1])]) << (16 * j)
			}
			b = nil
		}
		for lanes != 0 {
			shift := bits.TrailingZeros64(lanes) &^ 15
			lanes &^= uint64(0xffff) << shift
			j := base + shift/16
			link := &head[pairBD(d[j], d[j+1])]
			for *link != 0 {
				id := *link
				e := &terms[id]
				w := words[id-1]
				start := j - int(e.offset)
				end := start + len(w)
				work++
				ok := len(w) == 2
				if !ok && start >= 0 && end <= len(d) && d[start] == w[0] && d[end-1] == w[len(w)-1] {
					work += len(w) >> 4
					ok = bytes.Equal(d[start:end], w)
				}
				if work > 2*j+256 {
					// Abandon the pair index. The trie can replay this entire
					// row because setting a bit again has no effect.
					return false
				}
				if !ok {
					link = &e.next
					continue
				}
				emitBD(row, terms, id)
				left--
				*link = e.next
				e.next, removed = removed, id
			}
		}
	}
	for removed != 0 {
		e := &terms[removed]
		removed, e.next, head[e.key] = e.next, head[e.key], removed
	}
	return true
}

// Only branching trie nodes use dense transitions. At most 4096
// terminal words give fewer than 4096 such tables, under 4 MiB.
type nodeBD struct {
	edges                     *[256]int32
	first, next, fail, suffix int32
	word, seen                uint16
	label                     byte
}

func childBD(nodes []nodeBD, s int32, c byte) int32 {
	if edges := nodes[s].edges; edges != nil {
		return edges[c]
	}
	if u := nodes[s].first; u != 0 && nodes[u].label == c {
		return u
	}
	return 0
}

func advanceBD(nodes []nodeBD, s int32, c byte) int32 {
	for {
		u := childBD(nodes, s, c)
		if s == 0 || u != 0 {
			return u
		}
		s = nodes[s].fail
	}
}

func replayBD(files, words [][]byte, ids []uint16, terms []termBD, out []uint64, stride int) {
	capacity := 1
	for _, id := range ids {
		capacity += len(words[id-1])
	}
	nodes := make([]nodeBD, 1, capacity)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := childBD(nodes, s, c)
			if u == 0 {
				u = int32(len(nodes))
				first := nodes[s].first
				nodes = append(nodes, nodeBD{label: c, next: first})
				if first != 0 {
					if nodes[s].edges == nil {
						nodes[s].edges = new([256]int32)
						nodes[s].edges[nodes[first].label] = first
					}
					nodes[s].edges[c] = u
				}
				nodes[s].first = u
			}
			s = u
		}
		nodes[s].word = id
	}
	// In breadth-first order the failure state's terminal suffix is known.
	queue := make([]int32, 1, len(nodes))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := nodes[s].first; u != 0; u = nodes[u].next {
			queue = append(queue, u)
			if s == 0 {
				continue
			}
			f := advanceBD(nodes, nodes[s].fail, nodes[u].label)
			nodes[u].fail = f
			if nodes[f].word == 0 {
				f = nodes[f].suffix
			}
			nodes[u].suffix = f
		}
	}
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		stamp := uint16(i + 1)
		left := len(ids)
		var s int32
		for _, c := range d {
			s = advanceBD(nodes, s, c)
			u := s
			if nodes[u].word == 0 {
				u = nodes[u].suffix
			}
			// Seeing a terminal once accounts for all of its suffixes.
			for u != 0 && nodes[u].seen != stamp {
				emitBD(row, terms, nodes[u].word)
				nodes[u].seen = stamp
				left--
				u = nodes[u].suffix
			}
			if left == 0 {
				break
			}
		}
	}
}

func scanBD(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	if len(words) > 12 {
		for _, d := range files {
			total += len(d)
			longest = max(longest, len(d))
		}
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

	terms := make([]termBD, len(words)+1)
	ids := make([]uint16, 0, len(words))
	known := make(map[string]uint16, len(words))
	var single, seen [256]uint16
	ones := 0
	shortest := longest + 1
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if prior := known[string(w)]; prior != 0 {
			terms[id].duplicate, terms[prior].duplicate = terms[prior].duplicate, id
			continue
		}
		known[string(w)] = id
		if len(w) == 1 {
			single[w[0]] = id
			ones++
		} else {
			ids = append(ids, id)
			shortest = min(shortest, len(w))
		}
	}
	if ones > 0 && ones <= 4 {
		for b, id := range single {
			if id != 0 {
				for i, d := range files {
					if bytes.IndexByte(d, byte(b)) >= 0 {
						emitBD(out[i*stride:], terms, id)
					}
				}
			}
		}
	} else if ones > 0 {
		for i, d := range files {
			row := out[i*stride : (i+1)*stride]
			stamp := uint16(i + 1)
			remaining := ones
			for _, c := range d {
				if id := single[c]; id != 0 && seen[c] != stamp {
					emitBD(row, terms, id)
					seen[c] = stamp
					remaining--
					if remaining == 0 {
						break
					}
				}
			}
		}
	}
	if len(ids) <= 12 {
		for i, d := range files {
			if len(d) < shortest {
				continue
			}
			for _, id := range ids {
				if bytes.Contains(d, words[id-1]) {
					emitBD(out[i*stride:], terms, id)
				}
			}
		}
		return out
	}
	head := indexBD(files, words, total, ids, terms)
	for i, d := range files {
		if len(d) < shortest {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		if !probeBD(d, row, words, terms, head, len(ids)) {
			replayBD(files[i:], words, ids, terms, out[i*stride:], stride)
			break
		}
	}
	return out
}
