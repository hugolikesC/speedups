package main

import "bytes"

// Each Aho-Corasick transition packs a live prefix and an output ID.
// There are at most 2^18 prefix bytes and 4096 one-based word IDs.
const shiftBH = 19
const maskBH = (1 << shiftBH) - 1

type nodeBH struct {
	fork      *[256]uint32
	child     uint32
	back      uint32 // parent during construction, failure link during search
	peer      uint32 // next prefix at the same depth
	word      uint16
	key, last byte
}

// A single outgoing edge needs only a byte and its destination. Only
// actual forks need a full row, at most one fewer than the leaf count.
func (v *nodeBH) slotBH(b byte) *uint32 {
	if v.fork == nil {
		if v.child == 0 || b == v.key {
			v.key = b
			return &v.child
		}
		v.fork = new([256]uint32)
		v.fork[v.key] = v.child
	}
	return &v.fork[b]
}

type trieBH struct {
	single [256]uint32
	anchor []byte
	pair   []uint32
	nodes  []nodeBH
	next   []uint16
}

// The first byte is implicit. At the end of a failure walk,
// the preceding byte and the current byte determine the transition.
func (a *trieBH) advanceBH(state uint32, prev, b byte) uint32 {
	for state != 0 {
		v := &a.nodes[state]
		if v.fork != nil {
			if to := v.fork[b]; to != 0 {
				return to
			}
		} else if v.key == b {
			return v.child
		}
		state = v.back
	}
	return a.pair[uint16(b)<<8|uint16(prev)]
}

func (a *trieBH) buildBH(words [][]byte, longest, size int) {
	a.next = make([]uint16, len(words)+1)
	if size != 0 {
		a.pair = make([]uint32, 1<<16)
		a.nodes = make([]nodeBH, size+1)
	}
	var level [1024]uint32
	var used uint32
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		if a.anchor == nil {
			a.anchor = w[:min(8, len(w))]
		}
		for len(a.anchor) >= 2 && !bytes.HasPrefix(w, a.anchor) {
			a.anchor = a.anchor[:len(a.anchor)-1]
		}
		id := uint16(j + 1)
		if len(w) == 1 {
			a.next[id] = uint16(a.single[w[0]] >> shiftBH)
			a.single[w[0]] = uint32(id) << shiftBH
			continue
		}
		parent := uint32(w[0])
		slot := &a.pair[uint16(w[1])<<8|uint16(w[0])]
		for i := 1; i < len(w); i++ {
			if *slot == 0 {
				used++
				*slot = used
				a.nodes[used] = nodeBH{back: parent, peer: level[i], last: w[i]}
				level[i] = used
			}
			parent = *slot
			if i+1 < len(w) {
				slot = a.nodes[parent].slotBH(w[i+1])
			}
		}
		v := &a.nodes[parent]
		a.next[id], v.word = v.word, id
	}
	if size == 0 {
		return
	}
	for b, code := range a.single {
		if code == 0 {
			continue
		}
		row := a.pair[b<<8 : (b+1)<<8]
		for i, t := range row {
			if t == 0 {
				row[i] = code
			}
		}
	}

	// Process prefixes in increasing length. A failure transition
	// always uses a shorter prefix whose incoming edge is ready.
	for i, head := range level {
		for id := head; id != 0; id = a.nodes[id].peer {
			v := &a.nodes[id]
			var slot *uint32
			var fallback uint32
			if i == 1 {
				slot = &a.pair[uint32(v.last)<<8|v.back]
				fallback = a.single[v.last]
			} else {
				parent := &a.nodes[v.back]
				slot = parent.slotBH(v.last)
				fallback = a.advanceBH(parent.back, parent.last, v.last)
			}
			v.back = fallback & maskBH
			// Append the terminal suffix chain after any duplicate IDs.
			out := uint16(fallback >> shiftBH)
			if v.word != 0 {
				tail := v.word
				for a.next[tail] != 0 {
					tail = a.next[tail]
				}
				a.next[tail] = out
				out = v.word
			}
			// Leaves can report and fall back in a single transition.
			to := v.back
			if v.child != 0 {
				to = id
			}
			*slot = uint32(out)<<shiftBH | to
		}
	}
}

func (a *trieBH) scanBH(data []byte, row []uint64, remaining int) {
	code := a.single[data[0]]
	for i := 1; ; {
		// The first visit marks every terminal suffix. A previously
		// set bit proves the rest of this chain was already visited in
		// this document. No per-occurrence lists or clearing pass.
		for id := uint16(code >> shiftBH); id != 0; id = a.next[id] {
			j := id - 1
			bit := uint64(1) << (j & 63)
			if row[j>>6]&bit != 0 {
				break
			}
			row[j>>6] |= bit
			remaining--
			if remaining == 0 {
				return
			}
		}
		if i >= len(data) {
			return
		}
		if state := code & maskBH; state != 0 {
			prev := code
			code = a.advanceBH(state, data[i-1], data[i])
			// A self-loop on a repeated byte cannot add another word.
			for code == prev && i+32 < len(data) && bytes.Equal(data[i:i+32], data[i+1:i+33]) {
				i += 32
			}
			i++
		} else if len(a.anchor) >= 2 {
			// With no live prefix of length two, a common anchor
			// can only begin at the preceding byte or later.
			skip := bytes.Index(data[i-1:], a.anchor)
			if skip < 0 {
				return
			}
			i += skip
			code = a.pair[uint16(data[i])<<8|uint16(data[i-1])]
			i++
		} else if a.pair == nil {
			code = a.single[data[i]]
			i++
		} else {
			// Most unrelated byte pairs never touch the trie.
			for i < len(data) {
				code = a.pair[uint16(data[i])<<8|uint16(data[i-1])]
				i++
				if code != 0 {
					break
				}
			}
		}
	}
}

// At the input limits the matrix uses 8 MiB, nodes at most 6 MiB,
// fork rows under 4 MiB and the pair table 256 KiB.
func matchBH(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	if len(words) <= 12 {
		for i, f := range files {
			for j, w := range words {
				if bytes.Contains(f, w) {
					out[i] |= uint64(1) << j
				}
			}
		}
		return out
	}
	longest, total := 0, 0
	for _, f := range files {
		longest = max(longest, len(f))
		total += len(f)
	}
	active, size, shortest := 0, 0, longest+1
	for _, w := range words {
		if len(w) <= longest {
			active++
			size += len(w) - 1
			shortest = min(shortest, len(w))
		}
	}

	// Rough work in bytes. Include a per-file probe cost and charge
	// the trie for table initialization and processing prefix bytes.
	probes := int64(active) * int64(total+64*len(files))
	if active <= 12 || probes < int64((1<<19)+96*size) {
		for j, w := range words {
			if len(w) > longest {
				continue
			}
			for i, f := range files {
				if bytes.Contains(f, w) {
					out[i*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}
	var a trieBH
	a.buildBH(words, longest, size)
	for i, data := range files {
		if len(data) >= shortest {
			a.scanBH(data, out[i*stride:(i+1)*stride], active)
		}
	}
	return out
}
