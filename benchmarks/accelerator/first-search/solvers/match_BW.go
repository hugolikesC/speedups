package main

import "bytes"

type matrixBW struct {
	files, words [][]byte
	out          []uint64
	stride       int
}

func matchBW(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	m := matrixBW{files, words, make([]uint64, len(files)*stride), stride}
	if len(words) <= 6 {
		for f, file := range files {
			for i, w := range words {
				if bytes.Contains(file, w) {
					m.out[f] |= 1 << uint(i)
				}
			}
		}
		return m.out
	}
	longest, volume := 0, len(files) // even an empty row costs a direct lookup
	for _, file := range files {
		longest = max(longest, len(file))
		volume += len(file)
	}

	// A single short literal must not shorten the skip distance for
	// every longer word. Ignore impossible lengths before building tables.
	var groups [3][]int
	for i, w := range words {
		if len(w) > longest {
			continue
		}
		group := 2
		if len(w) == 1 {
			group = 0
		} else if len(w) < 5 {
			group = 1
		}
		groups[group] = append(groups[group], i)
	}
	for _, ids := range groups {
		if len(ids) == 0 {
			continue
		}
		if len(ids) <= 6 || volume <= 8192/len(ids) {
			for f, file := range files {
				for _, i := range ids {
					if bytes.Contains(file, words[i]) {
						m.out[f*stride+i/64] |= 1 << uint(i%64)
					}
				}
			}
		} else {
			m.skipBW(ids)
		}
	}
	return m.out
}

// Mix the q bytes ending just before end. A collision can only shorten
// a jump or add work to a list of exact comparisons.
func gramBW(s []byte, end, q int) int {
	k := int(s[end-1])
	if q >= 2 {
		k ^= 257 * int(s[end-2])
	}
	if q == 3 {
		k ^= 4051 * int(s[end-3])
	}
	return k
}

type bucketBW struct {
	head, jump, count uint16
}

func (m matrixBW) skipBW(ids []int) {
	shortest := len(m.words[ids[0]])
	for _, i := range ids {
		shortest = min(shortest, len(m.words[i]))
	}
	width := min(32, shortest)
	q := min(width, 3)
	size := 256
	for width > 1 && size < min(65536, 4*len(ids)*width) {
		size *= 2
	}
	table := make([]bucketBW, size)
	mask := size - 1
	for k := range table {
		table[k].jump = uint16(width - q + 1)
	}

	// Each word contributes one window. Prefer less crowded endpoints
	// when words share a prefix. Links use index+1 with zero for nil.
	next := make([]uint16, len(m.words))
	anchor := make([]uint16, len(m.words))
	for _, i := range ids {
		w := m.words[i]
		end := width
		key := gramBW(w, end, q) & mask
		if table[key].count > 0 && len(w) > width {
			for _, p := range [2]int{len(w), (width + len(w)) / 2} {
				k := gramBW(w, p, q) & mask
				if table[k].count < table[key].count {
					end, key = p, k
				}
			}
		}
		anchor[i] = uint16(end)
		next[i], table[key].head = table[key].head, uint16(i+1)
		table[key].count++
		// A match ending its window d bytes later would have to
		// contain the current gram d places before its endpoint.
		for d := 1; d <= width-q; d++ {
			k := gramBW(w, end-d, q) & mask
			table[k].jump = min(table[k].jump, uint16(d))
		}
	}

	found := make([]int, 0, len(ids))
	for f, file := range m.files {
		if len(file) < shortest {
			continue
		}
		row := m.out[f*m.stride : (f+1)*m.stride]
		found = found[:0]
		work := 0
		for end := width; end <= len(file) && len(found) < len(ids); {
			b := &table[gramBW(file, end, q)&mask]
			link := &b.head
			for *link != 0 {
				i := int(*link) - 1
				start := end - int(anchor[i])
				w := m.words[i]
				if start >= 0 && start+len(w) <= len(file) && bytes.Equal(file[start:start+len(w)], w) {
					row[i/64] |= 1 << uint(i%64)
					*link = next[i]
					found = append(found, i)
				} else {
					link = &next[i]
					work += 1 + len(w)/16
					// Repeated near misses can keep a bucket hot. Switch
					// once, rescanning this row with an exact automaton.
					if work > 1024+end {
						m.automatonBW(ids, f)
						return
					}
				}
			}
			end += int(b.jump)
		}
		// Remove each hit only for this file. Restore just those links.
		for _, i := range found {
			k := gramBW(m.words[i], int(anchor[i]), q) & mask
			next[i], table[k].head = table[k].head, uint16(i+1)
		}
	}
}

// Sparse Aho-Corasick fallback. Only the root has a dense byte table.
// Nodes, edges and the build queue are bounded by the total word length.
type nodeBW struct {
	first, sibling, fail, output uint32
	word, seen                   uint16
	label                        byte
}

func (m matrixBW) automatonBW(ids []int, from int) {
	capacity := 1
	for _, i := range ids {
		capacity += len(m.words[i])
	}
	nodes := make([]nodeBW, 1, capacity)
	edges := make(map[uint32]uint32, capacity)
	var root [256]uint32
	duplicate := make([]uint16, len(m.words))
	for _, i := range ids {
		var s uint32
		for _, c := range m.words[i] {
			key := s<<8 | uint32(c)
			child := edges[key]
			if child == 0 {
				child = uint32(len(nodes))
				nodes = append(nodes, nodeBW{sibling: nodes[s].first, label: c})
				nodes[s].first = child
				edges[key] = child
				if s == 0 {
					root[c] = child
				}
			}
			s = child
		}
		duplicate[i], nodes[s].word = nodes[s].word, uint16(i+1)
	}
	step := func(s uint32, c byte) uint32 {
		for s != 0 {
			if v := nodes[s].first; v != 0 {
				if nodes[v].label == c {
					return v
				}
				if nodes[v].sibling != 0 {
					if dest := edges[s<<8|uint32(c)]; dest != 0 {
						return dest
					}
				}
			}
			s = nodes[s].fail
		}
		return root[c]
	}
	queue := make([]uint32, 0, len(nodes))
	for s := nodes[0].first; s != 0; s = nodes[s].sibling {
		queue = append(queue, s)
	}
	for h := 0; h < len(queue); h++ {
		s := queue[h]
		for v := nodes[s].first; v != 0; v = nodes[v].sibling {
			p := step(nodes[s].fail, nodes[v].label)
			nodes[v].fail = p
			if nodes[p].word == 0 {
				p = nodes[p].output
			}
			nodes[v].output = p
			queue = append(queue, v)
		}
	}
	for f := from; f < len(m.files); f++ {
		var state uint32
		stamp := uint16(f + 1)
		pending := len(ids)
		for _, c := range m.files[f] {
			state = step(state, c)
			p := state
			if nodes[p].word == 0 {
				p = nodes[p].output
			}
			// A previously reported terminal already reported all its
			// suffixes. Each word index is visited at most once per file.
			for p != 0 && nodes[p].seen != stamp {
				nodes[p].seen = stamp
				for j := nodes[p].word; j != 0; j = duplicate[j-1] {
					i := int(j) - 1
					m.out[f*m.stride+i/64] |= 1 << uint(i%64)
					pending--
				}
				p = nodes[p].output
			}
			if pending == 0 {
				break
			}
		}
	}
}
