package main

import "bytes"

// One transition contains a state in the low 19 bits and a one-based
// output index in the top 13. There are at most 262145 trie nodes and
// 1 + 256 + (4096-1)/3 dense rows, so both ranges fit.
const shiftAY = 19
const maskAY = 1<<shiftAY - 1

type nodeAY struct {
	first, sibling uint32
	fail, code     uint32
	head, row, fan uint16
	key            byte
}

type machineAY struct {
	nodes []nodeAY
	rows  [][256]uint32
	next  []uint16
}

func (m *machineAY) insertAY(word []byte, id uint16) {
	var s uint32
	for depth, b := range word {
		n := &m.nodes[s]
		var child uint32
		if s == 0 || n.row != 0 {
			child = m.rows[n.row][b]
		} else {
			child = n.first
			for child != 0 && m.nodes[child].key != b {
				child = m.nodes[child].sibling
			}
		}
		if child == 0 {
			// Give every non-leaf first byte a row. Deeper nodes
			// get one only when a fourth edge is inserted.
			n.fan++
			if depth == 1 && n.fan == 1 || depth > 1 && n.fan == 4 {
				n.row = uint16(len(m.rows))
				m.rows = append(m.rows, [256]uint32{})
				for j := n.first; j != 0; j = m.nodes[j].sibling {
					m.rows[n.row][m.nodes[j].key] = j
				}
			}
			child = uint32(len(m.nodes))
			if s == 0 || n.row != 0 {
				m.rows[n.row][b] = child
			}
			old := n.first
			n.first = child
			m.nodes = append(m.nodes, nodeAY{key: b, sibling: old})
		}
		s = child
	}
	m.next[id] = m.nodes[s].head
	m.nodes[s].head = id
}

// Encoded states below len(rows) are direct row indices. Other states
// inspect at most three edges before following a shorter suffix.
func (m *machineAY) stepAY(s uint32, b byte) uint32 {
	base := uint32(len(m.rows))
	for s >= base {
		n := &m.nodes[s-base]
		for j := n.first; j != 0; j = m.nodes[j].sibling {
			if m.nodes[j].key == b {
				return m.nodes[j].code
			}
		}
		s = n.fail
	}
	return m.rows[s][b]
}

// Copy the nearest dense suffix and overlay the sparse suffixes in
// increasing length order. The depth is bounded by the longest term.
func (m *machineAY) inheritAY(dst *[256]uint32, s uint32) {
	base := uint32(len(m.rows))
	if s < base {
		*dst = m.rows[s]
		return
	}
	n := &m.nodes[s-base]
	m.inheritAY(dst, n.fail)
	for j := n.first; j != 0; j = m.nodes[j].sibling {
		dst[m.nodes[j].key] = m.nodes[j].code
	}
}

// Breadth-first construction replaces each raw row of trie edges
// with complete transitions. Failure states always have smaller depth.
func (m *machineAY) compileAY() {
	queue := make([]uint32, 1, len(m.nodes))
	m.rows[0] = [256]uint32{}
	for i := 0; i < len(queue); i++ {
		p := &m.nodes[queue[i]]
		var row *[256]uint32
		if i == 0 || p.row != 0 {
			row = &m.rows[p.row]
			if i != 0 {
				m.inheritAY(row, p.fail)
			}
		}
		for j := p.first; j != 0; j = m.nodes[j].sibling {
			n := &m.nodes[j]
			var f uint32
			if row != nil {
				f = row[n.key]
			} else {
				f = m.stepAY(p.fail, n.key)
			}
			n.fail = f & maskAY
			// Append suffix hits after all duplicate indices.
			tail := &n.head
			for *tail != 0 {
				tail = &m.next[*tail]
			}
			*tail = uint16(f >> shiftAY)
			// A leaf can report its hits and immediately fall back.
			state := n.fail
			if n.first != 0 {
				queue = append(queue, j)
				state = uint32(n.row)
				if state == 0 {
					state = uint32(len(m.rows)) + j
				}
			}
			n.code = uint32(n.head)<<shiftAY | state
			if row != nil {
				row[n.key] = n.code
			}
		}
	}
}

func directAY(files, words [][]byte, out []uint64, stride, longest int) []uint64 {
	for j, w := range words {
		if len(w) <= longest {
			for i, doc := range files {
				if len(doc) >= len(w) && bytes.Contains(doc, w) {
					out[i*stride+j/64] |= uint64(1) << (j % 64)
				}
			}
		}
	}
	return out
}

// matchAY builds a local Aho-Corasick machine for larger jobs. Dense
// transitions cover the root and common branches. Even at the input
// limits the nodes, rows and build queue together occupy under 9 MiB.
func matchAY(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	if len(words) <= 12 {
		return directAY(files, words, out, stride, 1024)
	}
	longest, volume := 0, 0
	for _, doc := range files {
		longest = max(longest, len(doc))
		volume += len(doc)
	}
	if longest == 0 {
		return out
	}
	count, size := 0, 0
	for _, w := range words {
		if len(w) <= longest {
			count++
			size += len(w)
		}
	}
	// Keep the library scan for few possible words or little work
	// compared with the cost of allocating and building the trie.
	if count <= 12 || int64(count)*int64(volume) <= int64(16384+6*size) {
		return directAY(files, words, out, stride, longest)
	}
	return scanAY(files, words, out, stride, longest, count, size)
}

func scanAY(files, words [][]byte, out []uint64, stride, longest, count, size int) []uint64 {
	m := machineAY{
		nodes: make([]nodeAY, 1, size+1),
		rows:  make([][256]uint32, 1, 1+min(256, count)+(count-1)/3),
		next:  make([]uint16, len(words)+1),
	}
	var need [1025]uint16
	for j, w := range words {
		if len(w) <= longest {
			m.insertAY(w, uint16(j+1))
			need[len(w)]++
		}
	}
	for i := 1; i < len(need); i++ {
		need[i] += need[i-1]
	}
	m.compileAY()
	base := uint32(len(m.rows))
	seen := make([]uint16, len(words)+1)
	single := m.nodes[0].fan == 1
	first := m.nodes[m.nodes[0].first].key
	for i, doc := range files {
		left := need[min(len(doc), 1024)]
		if left == 0 {
			continue
		}
		stamp := uint16(i + 1)
		bits := out[i*stride : (i+1)*stride]
		var s uint32
		for pos := 0; pos < len(doc); {
			if single && s == 0 && doc[pos] != first {
				skip := bytes.IndexByte(doc[pos:], first)
				if skip < 0 {
					break
				}
				pos += skip
			}
			b := doc[pos]
			pos++
			var code uint32
			if s < base {
				code = m.rows[s][b]
			} else {
				code = m.stepAY(s, b)
				if code&maskAY == s {
					// Every repetition has the same state and outputs.
					for pos < len(doc) && doc[pos] == b {
						pos++
					}
				}
			}
			s = code
			if s <= maskAY {
				continue
			}
			s &= maskAY
			// Seeing a hit a second time also certifies every suffix
			// after it. Each word is therefore reported at most once.
			for hit := uint16(code >> shiftAY); hit != 0 && seen[hit] != stamp; hit = m.next[hit] {
				seen[hit] = stamp
				j := hit - 1
				bits[j/64] |= uint64(1) << (j % 64)
				left--
			}
			if left == 0 {
				break
			}
		}
	}
	return out
}
