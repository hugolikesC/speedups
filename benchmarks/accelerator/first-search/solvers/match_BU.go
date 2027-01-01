package main

import "bytes"

// An Aho-Corasick state stores one child inline. Only the root and
// branching states need byte tables. A negative edge encodes ^row.
// word heads a list of one-based positions in the original request.
type nodeBU struct {
	edge, fail, output int32
	word, stamp, depth uint16
	label              byte
}

type trieBU struct {
	nodes []nodeBU
	rows  [][256]int32
	dup   []uint16
}

func (t *trieBU) insertBU(w []byte, id uint16) bool {
	var s int32
	for i, b := range w {
		e := t.nodes[s].edge
		if e > 0 {
			if t.nodes[e].label == b {
				s = e
				continue
			}
			e = ^int32(len(t.rows))
			t.rows = append(t.rows, [256]int32{})
			child := t.nodes[s].edge
			t.rows[^e][t.nodes[child].label] = child
			t.nodes[s].edge = e
		} else if e < 0 {
			if child := t.rows[^e][b]; child != 0 {
				s = child
				continue
			}
		}
		child := int32(len(t.nodes))
		t.nodes = append(t.nodes, nodeBU{depth: uint16(i + 1), label: b})
		if e < 0 {
			t.rows[^e][b] = child
		} else {
			t.nodes[s].edge = child
		}
		s = child
	}
	t.dup[id] = t.nodes[s].word
	t.nodes[s].word = id
	return t.dup[id] == 0
}

func (t *trieBU) advanceBU(s int32, b byte) int32 {
	for {
		e := t.nodes[s].edge
		if e < 0 {
			return t.rows[^e][b]
		}
		if e > 0 && t.nodes[e].label == b {
			return e
		}
		s = t.nodes[s].fail
	}
}

// Process shorter prefixes first. Each dense table inherits missing
// transitions from the longest proper suffix that is also a prefix.
func (t *trieBU) buildBU() {
	queue := make([]int32, 1, len(t.nodes))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		v := &t.nodes[s]
		v.output = t.nodes[v.fail].output
		if v.word != 0 {
			v.output = s
		}
		start := len(queue)
		if v.edge > 0 {
			queue = append(queue, v.edge)
		} else if v.edge < 0 {
			row := &t.rows[^v.edge]
			for b, u := range row {
				if u != 0 {
					queue = append(queue, u)
				} else if s != 0 {
					row[b] = t.advanceBU(v.fail, byte(b))
				}
			}
		} else if e := t.nodes[v.fail].edge; e < 0 {
			// A leaf can use the same transition table as its suffix.
			v.edge = e
		}
		if s != 0 {
			for _, u := range queue[start:] {
				t.nodes[u].fail = t.advanceBU(v.fail, t.nodes[u].label)
			}
		}
	}
}

func (t *trieBU) markBU(row []uint64, id uint16) {
	for ; id != 0; id = t.dup[id] {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

// This hash only rules out impossible starts. All hits must traverse
// exact byte transitions. Collisions can only shorten a skip.
func gramBU(w []byte) uint16 {
	_ = w[3]
	x := uint32(w[0]) | uint32(w[1])<<8 | uint32(w[2])<<16 | uint32(w[3])<<24
	return uint16((x * 0x9e3779b1) >> 16)
}

func (t *trieBU) scanBU(file []byte, row []uint64, doc, need uint16, last []byte, span int) {
	var s int32
	check, window := 0, span+3
	for i := 0; i < len(file); i++ {
		// The current prefix gives the earliest possible unfinished
		// start. Compare the window's final four bytes with their last
		// positions in the word prefixes, skipping only excluded starts.
		if span != 0 && i >= check && int(t.nodes[s].depth) < window {
			pos := i - int(t.nodes[s].depth)
			for {
				if pos > len(file)-window {
					return
				}
				skip := span - int(last[gramBU(file[pos+span-1:])])
				if skip == 0 {
					break
				}
				pos += skip
			}
			if pos >= i {
				s = 0
				i = pos
			}
			check = pos + window
		}
		s = t.advanceBU(s, file[i])
		for u := t.nodes[s].output; u != 0; {
			hit := &t.nodes[u]
			// A prior visit already reported all terminal suffixes too.
			if hit.stamp == doc {
				break
			}
			hit.stamp = doc
			t.markBU(row, hit.word)
			need--
			if need == 0 {
				return
			}
			u = t.nodes[hit.fail].output
		}
	}
}

func matchBU(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	longest, total := 0, 0
	for _, f := range files {
		longest = max(longest, len(f))
		total += len(f)
	}
	count, size, short, window, maxWord := 0, 0, 0, 16, 0
	for _, w := range words {
		if len(w) > longest {
			continue
		}
		count++
		size += len(w)
		maxWord = max(maxWord, len(w))
		if len(w) < 4 {
			short++
		} else {
			window = min(window, len(w))
		}
	}
	if count == 0 {
		return out
	}

	// Avoid constructing a trie for a few terms or very little data.
	// A few short words can use native search while longer ones skip.
	direct := count <= 12 || total < max(32768, 48*size)/count
	span := window - 3
	if short > 3 || total < 2048 {
		span = 0
	}
	var t trieBU
	var last []byte
	var eligible []uint16
	if !direct {
		// At most 262145 nodes and at most one row per word since
		// branching vertices are fewer than leaves. The trie, queue
		// and output need less than 20 MiB even at all input limits.
		eligible = make([]uint16, maxWord+1)
		t.nodes = make([]nodeBU, 1, size+1)
		t.nodes[0].edge = -1
		t.rows = make([][256]int32, 1, count+1)
		t.dup = make([]uint16, len(words)+1)
		if span != 0 {
			last = make([]byte, 1<<16)
		}
	}
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		if direct || len(w) < 4 && short <= 3 {
			for i, f := range files {
				if bytes.Contains(f, w) {
					out[i*stride+j/64] |= uint64(1) << (j % 64)
				}
			}
			continue
		}
		if !t.insertBU(w, uint16(j+1)) {
			continue
		}
		eligible[len(w)]++
		for k := 0; k < span; k++ {
			key := gramBU(w[k:])
			last[key] = max(last[key], byte(k+1))
		}
	}
	for k := 1; k < len(eligible); k++ {
		eligible[k] += eligible[k-1]
	}
	if direct || eligible[maxWord] <= 8 {
		// Any remaining groups can use one search and mask per terminal.
		for i := range t.nodes {
			id := t.nodes[i].word
			if id == 0 {
				continue
			}
			mask := make([]uint64, stride)
			t.markBU(mask, id)
			for j, f := range files {
				if bytes.Contains(f, words[id-1]) {
					for k, bits := range mask {
						out[j*stride+k] |= bits
					}
				}
			}
		}
		return out
	}
	t.buildBU()
	for i, file := range files {
		if need := eligible[min(len(file), maxWord)]; need != 0 {
			t.scanBU(file, out[i*stride:(i+1)*stride], uint16(i+1), need, last, span)
		}
	}
	return out
}
