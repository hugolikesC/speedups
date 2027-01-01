package main

import "bytes"

// IDs start at one. Identical literals share a probe, with one bit per input.
func markBJ(row []uint64, same []uint16, id uint16) {
	for ; id != 0; id = same[id] {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

type gateBJ struct {
	group, ceiling uint16
}

type groupBJ struct {
	begin, end uint16 // fixed range in the probe array
	live, doc  uint16 // exclusive active end, valid only in this document
}

type probeBJ struct {
	id, back, size uint16
	first, last    byte
}

func pairBJ(a, b byte) uint16 { return uint16(a)<<8 | uint16(b) }

// Sampled pair counts affect anchor choice only.
func indexBJ(files, words [][]byte, ids []uint16, total int) (*[65536]gateBJ, []groupBJ, []probeBJ) {
	// Carry the sample position across files so repeated headers don't
	// consume the whole sample. The odd stride exceeds total/2048, so
	// 16*2048 samples plus at most 4096 tie breakers fit in uint16.
	score := new([65536]uint16)
	step, start := 31+2*(total>>12), 1
	for _, data := range files {
		for ; start < len(data); start += step {
			end := min(start+16, len(data))
			for j := start; j < end; j++ {
				score[pairBJ(data[j-1], data[j])]++
			}
		}
		start -= max(0, len(data)-1)
	}

	// Count only occupied buckets, then pack their probes contiguously.
	gates := new([65536]gateBJ)
	groups := make([]groupBJ, 1, len(ids)+1)
	offsets := make([]uint16, len(ids))
	for i, id := range ids {
		w := words[id-1]
		k, back := pairBJ(w[0], w[1]), 1
		for j := 2; j < len(w); j++ {
			other := pairBJ(w[j-1], w[j])
			if score[other] < score[k] {
				k, back = other, j
			}
		}
		score[k]++
		offsets[i] = uint16(back)
		gate := &gates[k]
		if gate.group == 0 {
			gate.group = uint16(len(groups))
			gate.ceiling = uint16(len(files) + 1)
			groups = append(groups, groupBJ{})
		}
		groups[gate.group].end++
	}

	var end uint16
	for i := 1; i < len(groups); i++ {
		end += groups[i].end
		groups[i].begin, groups[i].end = end, end
	}
	probes := make([]probeBJ, len(ids))
	for i, id := range ids {
		w, back := words[id-1], offsets[i]
		g := &groups[gates[pairBJ(w[back-1], w[back])].group]
		g.begin--
		probes[g.begin] = probeBJ{id, back, uint16(len(w)), w[0], w[len(w)-1]}
	}
	return gates, groups, probes
}

func scanBJ(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	if len(words) > 12 {
		for _, data := range files {
			total += len(data)
			longest = max(longest, len(data))
		}
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for i, data := range files {
			if len(data) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(data, w) {
					out[i*stride+j/64] |= uint64(1) << uint(j&63)
				}
			}
		}
		return out
	}

	same := make([]uint16, len(words)+1)
	ids := make([]uint16, 0, len(words))
	known := make(map[string]uint16, len(words))
	var singles, seen [256]uint16
	var letters []byte
	var allIDs uint16
	shortest := longest
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if len(w) == 1 {
			c := w[0]
			if singles[c] == 0 {
				letters = append(letters, c)
			}
			same[id], singles[c] = singles[c], id
		} else if first := known[string(w)]; first != 0 {
			same[id], same[first] = same[first], id
		} else {
			known[string(w)] = id
			shortest = min(shortest, len(w))
			allIDs ^= id
			ids = append(ids, id)
		}
	}

	if len(letters) != 0 {
		for i, data := range files {
			row := out[i*stride : (i+1)*stride]
			if len(letters) <= 8 {
				for _, c := range letters {
					if bytes.IndexByte(data, c) >= 0 {
						markBJ(row, same, singles[c])
					}
				}
				continue
			}
			left, doc := len(letters), uint16(i+1)
			for _, c := range data {
				if id := singles[c]; id != 0 && seen[c] != doc {
					markBJ(row, same, id)
					seen[c] = doc
					left--
					if left == 0 {
						break
					}
				}
			}
		}
	}
	if len(ids) <= 12 {
		for i, data := range files {
			if len(data) < shortest {
				continue
			}
			for _, id := range ids {
				if bytes.Contains(data, words[id-1]) {
					markBJ(out[i*stride:], same, id)
				}
			}
		}
		return out
	}

	gates, groups, probes := indexBJ(files, words, ids, total)
	for i, data := range files {
		if len(data) < shortest {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		// Count down. One comparison skips both empty slots (ceiling
		// zero) and slots exhausted in this file (ceiling equal to doc).
		doc := uint16(len(files) - i)
		work, left, pending := 0, len(ids), allIDs
		for j := 1; j < len(data); j++ {
			gate := &gates[pairBJ(data[j-1], data[j])]
			if doc >= gate.ceiling {
				continue
			}
			g := &groups[gate.group]
			active := g.end
			if g.doc == doc {
				active = g.live
			}
			limit := active
			for p := g.begin; p < limit; {
				probe := probes[p]
				start := j - int(probe.back)
				end := start + int(probe.size)
				work++
				// A candidate extending past the right boundary can never
				// fit at a later occurrence. A negative start may still fit.
				if end <= len(data) && int(probe.size) <= len(data) {
					if probe.size > 2 {
						if start < 0 || data[start] != probe.first || data[end-1] != probe.last {
							p++
							continue
						}
						work += int(probe.size) >> 4
						if !bytes.Equal(data[start:end], words[probe.id-1]) {
							p++
							continue
						}
					}
					markBJ(row, same, probe.id)
				}
				// Move the retired probe behind the active prefix. The
				// swapped-in probe still needs testing at this position.
				left--
				pending ^= probe.id
				limit--
				if p < limit {
					probes[p], probes[limit] = probes[limit], probe
				}
			}
			// A new document sees the entire original range, in any
			// order. No clearing, list restoration or per-row copying.
			if limit == g.begin {
				gate.ceiling = doc
			} else if limit != active {
				g.live, g.doc = limit, doc
			}
			// Bound total verification cost even on a bad sample. Replay
			// this document and all remaining ones, retaining earlier bits.
			if work > 2*j+256 {
				replayBJ(files[i:], words, ids, same, out[i*stride:], stride)
				return out
			}
			if left <= 1 {
				// XOR cancels retired IDs. A future anchor can reach
				// back at most len(w)-1 bytes from position j+1.
				if left == 1 {
					w := words[pending-1]
					if bytes.Contains(data[max(0, j+2-len(w)):], w) {
						markBJ(row, same, pending)
					}
				}
				break
			}
		}
	}
	return out
}

// Sparse Aho-Corasick fallback. Allocate a 1 KiB table only on a second
// child. There are fewer branching nodes than distinct words. The trie
// has at most 262145 nodes and the result matrix takes at most 8 MiB.
type nodeBJ struct {
	edges                     *[256]int32
	child, next, fail, suffix int32
	id, seen                  uint16
	label                     byte
}

func edgeBJ(t []nodeBJ, s int32, c byte) int32 {
	if a := t[s].edges; a != nil {
		return a[c]
	}
	if u := t[s].child; u != 0 && t[u].label == c {
		return u
	}
	return 0
}

func followBJ(t []nodeBJ, s int32, c byte) int32 {
	for {
		if u := edgeBJ(t, s, c); u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func replayBJ(files, words [][]byte, ids, same []uint16, out []uint64, stride int) {
	capacity := 1
	for _, id := range ids {
		capacity += len(words[id-1])
	}
	t := make([]nodeBJ, 1, capacity)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := edgeBJ(t, s, c)
			if u == 0 {
				u = int32(len(t))
				prev := t[s].child
				t = append(t, nodeBJ{label: c, next: prev})
				if prev != 0 {
					if t[s].edges == nil {
						t[s].edges = new([256]int32)
						t[s].edges[t[prev].label] = prev
					}
					t[s].edges[c] = u
				}
				t[s].child = u
			}
			s = u
		}
		t[s].id = id
	}

	queue := make([]int32, 1, len(t))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := t[s].child; u != 0; u = t[u].next {
			queue = append(queue, u)
			if s != 0 {
				f := followBJ(t, t[s].fail, t[u].label)
				t[u].fail = f
				if t[f].id == 0 {
					f = t[f].suffix
				}
				t[u].suffix = f
			}
		}
	}
	for i, data := range files {
		row := out[i*stride : (i+1)*stride]
		doc, left := uint16(i+1), len(ids)
		var s int32
		for _, c := range data {
			s = followBJ(t, s, c)
			u := s
			if t[u].id == 0 {
				u = t[u].suffix
			}
			// Visiting a terminal once also marks all its suffixes.
			for u != 0 && t[u].seen != doc {
				markBJ(row, same, t[u].id)
				t[u].seen = doc
				left--
				u = t[u].suffix
			}
			if left == 0 {
				break
			}
		}
	}
}
