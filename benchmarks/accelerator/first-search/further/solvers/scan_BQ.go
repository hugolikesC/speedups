package main

import "bytes"

// Index zero ends a chain. Duplicate terms keep their own output bits.
type termBQ struct {
	same, next, key, offset uint16
}

func putBQ(row []uint64, terms []termBQ, id uint16) {
	for id != 0 {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
		id = terms[id].same
	}
}

// ASCII pairs have distinct slots. Other pairs can share slots, so
// every candidate, including a two-byte word, needs exact verification.
type tableBQ [1 << 14]uint16

func pairBQ(x, y byte) uint16 {
	return uint16(x&127)<<7 ^ uint16(y)
}

// Sample at most 8192 positions in the whole collection. The odd
// spacing varies the sampled columns of power-of-two sized records.
func sampleBQ(t *tableBQ, files [][]byte, total, count int) {
	budget := min(8192, max(512, 32*count))
	hop := ((total + budget - 1) / budget) | 1
	p := hop / 2
	for _, d := range files {
		for p < len(d) {
			if p > 0 {
				t[pairBQ(d[p-1], d[p])]++
			}
			p += hop
		}
		p -= len(d)
	}
}

// One walk over each word computes its bucket for duplicate detection
// and chooses an infrequent anchor. Spread ties across unused pairs.
func buildBQ(words [][]byte, longest int, terms []termBQ, t *tableBQ, scratch *[4096]uint16) (int, int) {
outer:
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		// The exclusive end offset is 1 for a single byte, at least
		// 2 for a pair, and remains zero for an omitted term.
		k, at, best := uint16(0), 1, uint16(65535)
		h := uint32(w[0])
		for i := 1; i < len(w); i++ {
			h = h*16777619 ^ uint32(w[i])
			v := pairBQ(w[i-1], w[i])
			if score := t[v]; score < best {
				k, at, best = v, i+1, score
			}
		}
		bucket := (h * 0x9e3779b1) >> 20
		for r := scratch[bucket]; r != 0; r = terms[r].next {
			if bytes.Equal(words[r-1], w) {
				terms[id].same, terms[r].same = terms[r].same, id
				continue outer
			}
		}
		terms[id] = termBQ{next: scratch[bucket], key: k, offset: uint16(at)}
		scratch[bucket] = id
		if at > 1 {
			t[k]++
		}
	}

	// Reuse the sample counters as heads, and the duplicate buckets
	// as two lists of representatives growing from opposite ends.
	clear(t[:])
	n, singles := 0, len(scratch)
	for i := 1; i < len(terms); i++ {
		e := &terms[i]
		if e.offset == 1 {
			singles--
			scratch[singles] = uint16(i)
		} else if e.offset > 1 {
			scratch[n] = uint16(i)
			n++
			e.next, t[e.key] = t[e.key], uint16(i)
		}
	}
	return singles, n
}

func directBQ(files, words [][]byte, out []uint64, stride int, ids []uint16, terms []termBQ) {
	for i, d := range files {
		if len(d) == 0 {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		if ids == nil {
			for j, w := range words {
				if bytes.Contains(d, w) {
					row[j>>6] |= 1 << uint(j&63)
				}
			}
		} else {
			for _, id := range ids {
				if bytes.Contains(d, words[id-1]) {
					putBQ(row, terms, id)
				}
			}
		}
	}
}

func singlesBQ(files, words [][]byte, out []uint64, stride int, ids []uint16, terms []termBQ) {
	if len(ids) <= 12 {
		directBQ(files, words, out, stride, ids, terms)
		return
	}
	var byByte, seen [256]uint16
	for _, id := range ids {
		byByte[words[id-1][0]] = id
	}
	for i, d := range files {
		left, stamp := len(ids), uint16(i+1)
		for _, c := range d {
			if id := byByte[c]; id != 0 && seen[c] != stamp {
				putBQ(out[i*stride:], terms, id)
				seen[c] = stamp
				left--
				if left == 0 {
					break
				}
			}
		}
	}
}

// Probe four adjacent pairs with independent loads in the common miss
// case. Return the end index of the first possible pair, or len(data).
func seekBQ(data []byte, t *tableBQ) int {
	n := len(data)
	for len(data) >= 5 {
		a := t[pairBQ(data[0], data[1])]
		b := t[pairBQ(data[1], data[2])]
		c := t[pairBQ(data[2], data[3])]
		d := t[pairBQ(data[3], data[4])]
		if a|b|c|d != 0 {
			break
		}
		data = data[4:]
	}
	for j := 1; j < len(data); j++ {
		if t[pairBQ(data[j-1], data[j])] != 0 {
			return n - len(data) + j
		}
	}
	return n
}

func indexedBQ(files, words [][]byte, out []uint64, stride, total, longest int) {
	var table tableBQ
	var scratch [4096]uint16
	var small [257]termBQ
	terms := small[:]
	if len(words) >= len(terms) {
		terms = make([]termBQ, len(words)+1)
	} else {
		terms = terms[:len(words)+1]
	}
	sampleBQ(&table, files, total, len(words))
	singles, n := buildBQ(words, longest, terms, &table, &scratch)
	if singles < len(scratch) {
		singlesBQ(files, words, out, stride, scratch[singles:], terms)
	}
	ids := scratch[:n]
	if n <= 12 {
		if n > 0 {
			directBQ(files, words, out, stride, ids, terms)
		}
		return
	}
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		var removed uint16
		work, left := 0, len(ids)
		for pos := 0; pos < len(d) && left != 0; {
			pos += seekBQ(d[pos:], &table)
			if pos == len(d) {
				break
			}
			link := &table[pairBQ(d[pos-1], d[pos])]
			for *link != 0 {
				id := *link
				e := &terms[id]
				w := words[id-1]
				start := pos + 1 - int(e.offset)
				end := start + len(w)
				if start >= 0 && end <= len(d) && d[start] == w[0] && d[end-1] == w[len(w)-1] {
					if len(w) == 2 || bytes.Equal(d[start:end], w) {
						putBQ(row, terms, id)
						*link = e.next
						e.next, removed = removed, id
						left--
						continue
					}
					work += len(w) >> 4
				}
				work++
				if work > 2*pos+256 {
					// A dense collision run can defeat any sample.
					// Replay this document by OR, then use the trie.
					fallbackBQ(files[i:], words, ids, terms, out[i*stride:], stride)
					return
				}
				link = &e.next
			}
		}
		for removed != 0 {
			e := &terms[removed]
			removed, e.next, table[e.key] = e.next, table[e.key], removed
		}
	}
}

func scanBQ(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	if len(words) > 12 {
		for _, d := range files {
			total += len(d)
			longest = max(longest, len(d))
		}
		if total == 0 {
			return out
		}
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 160<<10 {
		directBQ(files, words, out, stride, nil, nil)
	} else {
		indexedBQ(files, words, out, stride, total, longest)
	}
	return out
}

// Aho-Corasick fallback. Only branching states need 256-way tables.
// A trie with k words has at most k leaves and k-1 branching states.
type nodeBQ struct {
	child, sibling, fail, output int32
	table, word, seen            uint16
	label                        byte
}
type trieBQ struct {
	nodes  []nodeBQ
	tables [][256]int32
}

func (t *trieBQ) edgeBQ(s int32, c byte) int32 {
	n := &t.nodes[s]
	if n.table != 0 {
		return t.tables[n.table][c]
	}
	if u := n.child; u != 0 && t.nodes[u].label == c {
		return u
	}
	return 0
}

func (t *trieBQ) followBQ(s int32, c byte) int32 {
	for {
		u := t.edgeBQ(s, c)
		if u != 0 || s == 0 {
			return u
		}
		s = t.nodes[s].fail
	}
}

func fallbackBQ(files, words [][]byte, ids []uint16, terms []termBQ, out []uint64, stride int) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := trieBQ{make([]nodeBQ, 1, size), make([][256]int32, len(ids))}
	var branches uint16
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := t.edgeBQ(s, c)
			if u == 0 {
				u = int32(len(t.nodes))
				prev := t.nodes[s].child
				t.nodes = append(t.nodes, nodeBQ{label: c, sibling: prev})
				if prev != 0 {
					n := &t.nodes[s]
					if n.table == 0 {
						branches++
						n.table = branches
						t.tables[n.table][t.nodes[prev].label] = prev
					}
					t.tables[n.table][c] = u
				}
				t.nodes[s].child = u
			}
			s = u
		}
		t.nodes[s].word = id
	}
	q := make([]int32, 1, len(t.nodes))
	for i := 0; i < len(q); i++ {
		s := q[i]
		for u := t.nodes[s].child; u != 0; u = t.nodes[u].sibling {
			q = append(q, u)
			if s != 0 {
				f := t.followBQ(t.nodes[s].fail, t.nodes[u].label)
				t.nodes[u].fail = f
				if t.nodes[f].word == 0 {
					f = t.nodes[f].output
				}
				t.nodes[u].output = f
			}
		}
	}
	for i, d := range files {
		remaining := len(ids)
		stamp := uint16(i + 1)
		var s int32
		for _, c := range d {
			s = t.followBQ(s, c)
			u := s
			if t.nodes[u].word == 0 {
				u = t.nodes[u].output
			}
			// Once visited, every terminal suffix has also been seen.
			for u != 0 && t.nodes[u].seen != stamp {
				putBQ(out[i*stride:], terms, t.nodes[u].word)
				t.nodes[u].seen = stamp
				remaining--
				u = t.nodes[u].output
			}
			if remaining == 0 {
				break
			}
		}
	}
}
