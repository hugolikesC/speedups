package main

import "bytes"

// One-based IDs refer to original output positions. Equal words share
// one search. next links a pair bucket, then a suffix chain if needed.
type termAE struct {
	word           []byte
	dup, next, off uint16
}

func hitAE(row []uint64, id uint16) bool { return row[(id-1)>>6]&(1<<((id-1)&63)) != 0 }

func emitAE(row []uint64, terms []termAE, id uint16) {
	for id != 0 {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
		id = terms[id].dup
	}
}

func pairAE(a, b byte) uint16 { return uint16(a)<<8 | uint16(b) }

// Sample just enough pairs to avoid common anchors. A tie favors the
// suffix. Increasing the count on assignment spreads similar patterns.
func bucketsAE(files [][]byte, terms []termAE, ids []uint16, left int) []uint16 {
	freq := make([]uint16, 1<<16) // at most 16384 sampled pairs and 4096 assignments
	for j := 0; j < len(files) && left > 0; j++ {
		f := files[j]
		for i := 1; i < len(f) && left > 0; i++ {
			freq[pairAE(f[i-1], f[i])]++
			left--
		}
	}
	for _, id := range ids {
		t := &terms[id]
		w := t.word
		pos := len(w) - 2
		k := pairAE(w[pos], w[pos+1])
		for i := pos - 1; i >= 0 && freq[k] != 0; i-- {
			p := pairAE(w[i], w[i+1])
			if freq[p] < freq[k] {
				k, pos = p, i
			}
		}
		freq[k]++
		t.off = uint16(pos)
	}
	clear(freq) // reuse the sample table as the bucket heads
	for _, id := range ids {
		t := &terms[id]
		k := pairAE(t.word[t.off], t.word[t.off+1])
		t.next, freq[k] = freq[k], id
	}
	return freq
}

// Charge one per candidate plus the full length of every comparison.
// On excessive collisions, rebuild once as a failure automaton.
func probeAE(f []byte, row []uint64, terms []termAE, head []uint16, remaining, budget int) int {
	for i := 1; i < len(f); i++ {
		for id := head[pairAE(f[i-1], f[i])]; id != 0; id = terms[id].next {
			budget--
			if budget < 0 {
				return -1
			}
			t := &terms[id]
			start := i - 1 - int(t.off)
			if start < 0 || start+len(t.word) > len(f) || hitAE(row, id) {
				continue
			}
			budget -= len(t.word)
			if len(t.word) == 2 || bytes.Equal(f[start:start+len(t.word)], t.word) {
				emitAE(row, terms, id)
				remaining--
				if remaining == 0 {
					return max(budget, 0)
				}
			}
		}
	}
	return budget
}

// Aho-Corasick with a two-byte root. Only branching nodes need a dense
// transition row. There are fewer of those than distinct words.
type nodeAE struct {
	child, sibling, fail uint32
	term                 uint16
	last                 byte
	table                *[256]uint32
}
type trieAE struct {
	pair  [1 << 16]uint32
	nodes []nodeAE
}

func (t *trieAE) stepAE(state uint32, k uint16) uint32 {
	for state != 0 {
		p := &t.nodes[state]
		j := p.child
		if p.table != nil {
			j = p.table[byte(k)]
		}
		if j != 0 && t.nodes[j].last == byte(k) {
			return j
		}
		state = p.fail
	}
	return t.pair[k]
}

func buildAE(terms []termAE, ids []uint16, size int) *trieAE {
	t := &trieAE{nodes: make([]nodeAE, 1, size+1)}
	queue := make([]uint32, 0, size)
	for _, id := range ids {
		w := terms[id].word
		k := pairAE(w[0], w[1])
		v := t.pair[k]
		if v == 0 {
			v = uint32(len(t.nodes))
			t.pair[k] = v
			t.nodes = append(t.nodes, nodeAE{last: w[1]})
			queue = append(queue, v)
		}
		for _, ch := range w[2:] {
			u := t.nodes[v].child
			for u != 0 && t.nodes[u].last != ch {
				u = t.nodes[u].sibling
			}
			if u == 0 {
				u = uint32(len(t.nodes))
				t.nodes = append(t.nodes, nodeAE{sibling: t.nodes[v].child, last: ch})
				t.nodes[v].child = u
			}
			v = u
		}
		t.nodes[v].term = id
	}
	for i := 0; i < len(queue); i++ {
		p := &t.nodes[queue[i]]
		suffix := t.nodes[p.fail].term
		if p.term != 0 {
			terms[p.term].next = suffix
		} else {
			p.term = suffix
		}
		if p.child != 0 && t.nodes[p.child].sibling != 0 {
			p.table = new([256]uint32)
		}
		for j := p.child; j != 0; j = t.nodes[j].sibling {
			child := &t.nodes[j]
			if p.table != nil {
				p.table[child.last] = j
			}
			child.fail = t.stepAE(p.fail, pairAE(p.last, child.last))
			queue = append(queue, j)
		}
	}
	return t
}

func (t *trieAE) scanAE(f []byte, row []uint64, terms []termAE) {
	var state uint32
	for i := 1; i < len(f); i++ {
		state = t.stepAE(state, pairAE(f[i-1], f[i]))
		// An already reported terminal has also reported every suffix.
		for id := t.nodes[state].term; id != 0 && !hitAE(row, id); id = terms[id].next {
			emitAE(row, terms, id)
		}
	}
}

func matchAE(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	for _, f := range files {
		total += len(f)
		longest = max(longest, len(f))
	}
	if total == 0 {
		return out
	}
	if len(words) <= 12 || total+32*len(files) <= (1<<18)/len(words) {
		for i, f := range files {
			for j, w := range words {
				if bytes.Contains(f, w) {
					out[i*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}

	terms := make([]termAE, len(words)+1)
	unique := make(map[string]uint16, len(words))
	var simple, ids []uint16
	size := 0
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id, key := uint16(j+1), string(w)
		if first := unique[key]; first != 0 {
			terms[id].dup, terms[first].dup = terms[first].dup, id
			continue
		}
		unique[key] = id
		terms[id].word = w
		if len(w) == 1 {
			simple = append(simple, id)
		} else {
			ids = append(ids, id)
			size += len(w)
		}
	}
	var head []uint16
	if len(ids) <= 12 {
		simple = append(simple, ids...)
	} else {
		head = bucketsAE(files, terms, ids, min(16384, total/8))
	}
	var trie *trieAE
	var seen [256]uint16
	budget := size + 8192
	for i, f := range files {
		if len(f) == 0 {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		if head != nil {
			// An easy file cannot grant unbounded credit to a repetitive one.
			budget = probeAE(f, row, terms, head, len(ids), min(size+8192, budget)+4*len(f))
			if budget < 0 {
				trie = buildAE(terms, ids, size)
				head = nil
				clear(row) // restart this file with complete suffix chains
			}
		}
		if trie != nil {
			trie.scanAE(f, row, terms)
		}
		stamp := uint16(i + 1)
		if len(simple) > 12 {
			for _, b := range f {
				seen[b] = stamp
			}
		}
		for _, id := range simple {
			w := terms[id].word
			indexed := len(simple) > 12 && len(w) == 1
			if indexed && seen[w[0]] == stamp || !indexed && bytes.Contains(f, w) {
				emitAE(row, terms, id)
			}
		}
	}
	return out
}
