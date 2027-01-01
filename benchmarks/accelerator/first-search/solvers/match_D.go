package main

import "bytes"

// Aho-Corasick packs a state into 19 bits and a one-based word index
// into the remaining 13. Dense states use row numbers. A sparse state
// uses sparseD plus its trie index, at most 2^14 + 2^18.
const (
	sparseD = 1 << 14
	shiftD  = 19
	outputD = 1 << shiftD
	maskD   = outputD - 1
)

type nodeD struct {
	child, sibling, token, fail uint32
	label                       byte
	shallow                     bool
}

type reportD struct{ duplicate, suffix, seen uint16 }

type machineD struct {
	nodes    []nodeD
	rows     [][256]uint32
	reports  []reportD
	distinct int
}

// Every sparse state has a single outgoing trie edge. Its child and
// label fields hold that edge's compiled transition and input byte.
func (m *machineD) stepD(s uint32, b byte) uint32 {
	for s >= sparseD {
		p := &m.nodes[s-sparseD]
		if p.label == b {
			return p.child
		}
		s = p.fail
	}
	return m.rows[s][b]
}

// A dense row inherits the closest applicable edge on its failure
// chain. A real trie edge always has a nonzero token, even for a leaf.
func (m *machineD) inheritD(row *[256]uint32, s uint32) {
	if s < sparseD {
		*row = m.rows[s]
		return
	}
	for s >= sparseD {
		p := &m.nodes[s-sparseD]
		if row[p.label] == 0 {
			row[p.label] = p.child
		}
		s = p.fail
	}
	for i, t := range m.rows[s][:] {
		if row[i] == 0 {
			row[i] = t
		}
	}
}

func buildD(words [][]byte, longest, size, depth int) machineD {
	m := machineD{nodes: make([]nodeD, 1, size+1), reports: make([]reportD, len(words)+1)}
	var first [256]uint32
	for j, word := range words {
		if len(word) > longest {
			continue
		}
		s := uint32(0)
		for i, b := range word {
			child := first[b]
			if i != 0 {
				child = m.nodes[s].child
				for child != 0 && m.nodes[child].label != b {
					child = m.nodes[child].sibling
				}
			}
			if child == 0 {
				child = uint32(len(m.nodes))
				m.nodes = append(m.nodes, nodeD{sibling: m.nodes[s].child, label: b, shallow: i < depth})
				m.nodes[s].child = child
				if i == 0 {
					first[b] = child
				}
			}
			s = child
		}
		old := uint16(m.nodes[s].token >> shiftD)
		if old == 0 {
			m.distinct++
		}
		m.reports[j+1].duplicate = old
		m.nodes[s].token = uint32(j+1) << shiftD
	}

	// At most 4095 branching nodes plus the root and up to 256+4096
	// shallow states. Leaves need no state after reporting their word.
	count := uint32(0)
	for i := range m.nodes {
		p := &m.nodes[i]
		if p.child == 0 {
			continue
		}
		if i == 0 || p.shallow || m.nodes[p.child].sibling != 0 {
			p.token |= count
			count++
		} else {
			p.token |= sparseD + uint32(i)
		}
	}
	m.rows = make([][256]uint32, count)
	// Breadth-first order ensures a node's failure transitions and
	// nearest terminal suffix are available before the node needs them.
	queue := make([]uint32, 1, len(m.nodes))
	for head := 0; head < len(queue); head++ {
		id := queue[head]
		p := &m.nodes[id]
		s := p.token & maskD
		if id != 0 && s < sparseD {
			m.inheritD(&m.rows[s], p.fail)
		}
		for j := p.child; j != 0; j = m.nodes[j].sibling {
			q := &m.nodes[j]
			var fallback uint32
			if id != 0 {
				fallback = m.stepD(p.fail, q.label)
			}
			q.fail = fallback & maskD
			if word := q.token >> shiftD; word != 0 {
				m.reports[word].suffix = uint16(fallback >> shiftD)
			} else {
				q.token |= fallback &^ maskD
			}
			if q.child == 0 {
				q.token |= q.fail
			} else {
				queue = append(queue, j)
			}
			if s < sparseD {
				m.rows[s][q.label] = q.token
			} else {
				// The parent has been processed and no more insertions
				// occur. Replace this single-child list by the edge.
				p.child, p.label = q.token, q.label
			}
		}
	}
	return m
}

func (m *machineD) scanD(file []byte, row []uint64, epoch uint16) {
	state := uint32(0)
	left := m.distinct
	for i := 0; i < len(file); i++ {
		b := file[i]
		var t uint32
		if state < sparseD {
			t = m.rows[state][b]
		} else {
			t = m.stepD(state, b)
			// A run in a self-loop would report the same words again.
			if t&maskD == state {
				for i+1 < len(file) && file[i+1] == b {
					i++
				}
			}
		}
		if t < outputD {
			state = t
			continue
		}
		state = t & maskD
		// A previously seen terminal has already reported its entire
		// suffix chain. Each word bit is therefore written at most once.
		for h := uint16(t >> shiftD); h != 0 && m.reports[h].seen != epoch; h = m.reports[h].suffix {
			m.reports[h].seen = epoch
			left--
			for j := h; j != 0; j = m.reports[j].duplicate {
				k := j - 1
				row[k>>6] |= uint64(1) << (k & 63)
			}
		}
		if left == 0 {
			return
		}
	}
}

func matchD(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	longest, volume := 0, 0
	for _, file := range files {
		longest = max(longest, len(file))
		volume += len(file)
	}
	size, active, shortest := 0, 0, longest+1
	for _, word := range words {
		if len(word) <= longest {
			size += len(word)
			active++
			shortest = min(shortest, len(word))
		}
	}
	if active == 0 {
		return out
	}
	// For a handful of needles or very little input, avoid building
	// the trie. Count a fixed call cost as well as bytes to scan.
	if active <= 12 || int64(volume+32*len(files))*int64(active) <= int64(48*size+1024*active) {
		for j, word := range words {
			if len(word) > longest {
				continue
			}
			for i, file := range files {
				if bytes.Contains(file, word) {
					out[i*stride+j/64] |= uint64(1) << uint(j&63)
				}
			}
		}
		return out
	}
	// Materialize a second prefix level only with enough input to
	// amortize a 1 KiB row per term. The worst case uses 8.25 MiB
	// of rows and under 24 MiB in total, including the bit matrix.
	depth := 1
	if volume >= 1024*active {
		depth = 2
	}
	// If all possible terms share a prefix, nothing can match before
	// its first occurrence. Some requests can skip construction entirely.
	prefix := words[0]
	for j := 1; j < len(words) && len(prefix) > 0; j++ {
		k := 0
		for k < min(len(prefix), len(words[j])) && prefix[k] == words[j][k] {
			k++
		}
		prefix = prefix[:k]
	}
	var m machineD
	for i, file := range files {
		if len(prefix) > 0 {
			start := bytes.Index(file, prefix)
			if start < 0 {
				continue
			}
			file = file[start:]
		}
		if len(file) >= shortest {
			if m.rows == nil {
				m = buildD(words, longest, size, depth)
			}
			m.scanD(file, out[i*stride:(i+1)*stride], uint16(i+1))
		}
	}
	return out
}
