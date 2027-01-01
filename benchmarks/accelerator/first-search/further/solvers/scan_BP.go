package main

import (
	"bytes"
	"math/bits"
)

// References to query positions and to bucket records are one-based.
type probeBP struct{ id, offset, key, next uint16 }

func markBP(row []uint64, same []uint16, id uint16) {
	for ; id != 0; id = same[id] {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

// A two-byte key is exact. Four-byte keys are only routing hints.
func keyBP(b []byte, width int) uint16 {
	if width == 2 {
		return uint16(b[0]) | uint16(b[1])<<8
	}
	_ = b[3]
	v := uint32(b[0]) | uint32(b[1])<<8 | uint32(b[2])<<16 | uint32(b[3])<<24
	return uint16((v * 2654435761) >> 16)
}

func loadBP(p []byte) uint64 {
	_ = p[7]
	return uint64(p[0]) | uint64(p[1])<<8 | uint64(p[2])<<16 | uint64(p[3])<<24 |
		uint64(p[4])<<32 | uint64(p[5])<<40 | uint64(p[6])<<48 | uint64(p[7])<<56
}

const lanesBP uint64 = 0x0101010101010101

// A pair can only occur if both bytes agree on every bit shared by
// all selected pairs. A borrow may flag extra lanes, never hide a match.
type filterBP struct{ mask0, mask1, want0, want1 uint64 }

func (f filterBP) candidatesBP(d []byte) uint64 {
	mismatch := (loadBP(d)&f.mask0 ^ f.want0) | (loadBP(d[1:])&f.mask1 ^ f.want1)
	return (mismatch - lanesBP) &^ mismatch & (lanesBP << 7)
}

// Require at least seven eighths of lookups to be avoidable on a sample.
// Estimate separately for each file since the byte distribution can change.
func (f filterBP) sparseBP(d []byte) bool {
	if f.mask0|f.mask1 == 0 || len(d) < 129 {
		return false
	}
	hits := 0
	for i := 0; i < 128 && hits <= 16; i += 8 {
		hits += bits.OnesCount64(f.candidatesBP(d[i:]))
	}
	return hits <= 16
}

// Take the least frequent consecutive run of 'gap' keys in a word.
// Exactly one offset in that run aligns with a multiple of gap in the
// document, whatever the start position of a complete occurrence.
func buildBP(files, words [][]byte, ids []uint16, total, width, gap int, head *[65536]uint16) ([]probeBP, filterBP) {
	freq := new([65536]uint16)
	// At most 16384 plus the document count samples, then <= 6*4096
	// increments from chosen keys, so the scores fit in sixteen bits.
	step := 1 + total/16384
	for _, d := range files {
		for i := 0; i <= len(d)-width; i += step {
			freq[keyBP(d[i:], width)]++
		}
	}
	required, possible := uint16(0xffff), uint16(0)
	probes := make([]probeBP, 1, 1+gap*len(ids))
	for _, id := range ids {
		w := words[id-1]
		pos, best, sum := 0, 1<<30, 0
		for k := 0; k <= len(w)-width; k++ {
			sum += int(freq[keyBP(w[k:], width)])
			if k >= gap {
				sum -= int(freq[keyBP(w[k-gap:], width)])
			}
			if k+1 >= gap && sum < best {
				pos, best = k+1-gap, sum
				if best == 0 {
					break
				}
			}
		}
		for j := pos; j < pos+gap; j++ {
			key := keyBP(w[j:], width)
			required, possible = required&key, possible|key
			freq[key]++
			probes = append(probes, probeBP{id, uint16(j), key, head[key]})
			head[key] = uint16(len(probes) - 1)
		}
	}
	if width != 2 {
		return probes, filterBP{}
	}
	common := required | ^possible
	return probes, filterBP{uint64(byte(common)) * lanesBP, uint64(common>>8) * lanesBP,
		uint64(byte(required)) * lanesBP, uint64(required>>8) * lanesBP}
}

func scanBP(files, words [][]byte) []uint64 {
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

	same := make([]uint16, len(words)+1)
	known := make(map[string]uint16, len(words))
	ids := make([]uint16, 0, len(words))
	short := 0
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if lead := known[string(w)]; lead != 0 {
			same[id], same[lead] = same[lead], id
			continue
		}
		known[string(w)] = id
		if len(w) < 5 {
			short++
		}
		ids = append(ids, id)
	}

	// Remove rare short exceptions so that long words can use a wider stride.
	var single [256]uint16
	ones, shortest := 0, 1024
	keep := ids[:0]
	for _, id := range ids {
		w := words[id-1]
		switch {
		case len(ids) <= 12 || len(w) < 5 && short <= 2 && len(ids) >= 48:
			for i, d := range files {
				if bytes.Contains(d, w) {
					markBP(out[i*stride:], same, id)
				}
			}
		case len(w) == 1:
			single[w[0]], ones = id, ones+1
		default:
			shortest = min(shortest, len(w))
			keep = append(keep, id)
		}
	}
	ids = keep
	if ones > 0 {
		var seen [256]uint16
		for i, d := range files {
			stamp, left := uint16(i+1), ones
			for _, b := range d {
				if id := single[b]; id != 0 && seen[b] != stamp {
					markBP(out[i*stride:], same, id)
					seen[b], left = stamp, left-1
					if left == 0 {
						break
					}
				}
			}
		}
	}
	if len(ids) == 0 {
		return out
	}

	width, gap := 2, 1
	if shortest >= 5 {
		width, gap = 4, min(shortest-3, 6)
	}
	head := new([65536]uint16)
	probes, filter := buildBP(files, words, ids, total, width, gap, head)
	for i, d := range files {
		if len(d) < shortest {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		parallel := filter.sparseBP(d)
		left, work, candidates := len(ids), 0, 0
		var removed uint16
		for j := 0; j <= len(d)-width && left > 0; j += gap {
			if parallel && len(d)-j >= 9 {
				active := filter.candidatesBP(d[j:])
				if active == 0 {
					j += 7
					continue
				}
				j += bits.TrailingZeros64(active) >> 3
				// Stop filtering if the initially sparse prefix was unrepresentative.
				candidates++
				parallel = candidates <= 32 || 4*candidates <= j+1
			}
			for link := &head[keyBP(d[j:], width)]; *link != 0; {
				p := *link
				q := &probes[p]
				id := q.id
				if gap == 1 || row[(id-1)>>6]&(uint64(1)<<((id-1)&63)) == 0 {
					w := words[id-1]
					start := j - int(q.offset)
					end := start + len(w)
					work++
					hit := len(w) == 2
					if !hit && start >= 0 && end <= len(d) && d[start] == w[0] && d[end-1] == w[len(w)-1] {
						work += len(w) >> 4
						hit = bytes.Equal(d[start:end], w)
					}
					if work > 2*j+256 {
						// Replay this document and all remaining ones. Bits
						// already set by successful probes stay valid.
						replayBP(files[i:], words, ids, same, out[i*stride:], stride)
						return out
					}
					if !hit {
						link = &q.next
						continue
					}
					markBP(row, same, id)
					left--
				}
				// Retire each aligned copy on its next visit after a hit.
				*link = q.next
				q.next, removed = removed, p
			}
		}
		for removed != 0 {
			p := &probes[removed]
			removed, p.next, head[p.key] = p.next, head[p.key], removed
		}
	}
	return out
}

// Aho-Corasick fallback for frequent failed probes. Only branching nodes
// get a full transition table. There are fewer of these than distinct
// words, even with the maximum total of 256 KiB of word bytes.
type nodeBP struct {
	branches                  *[256]int32
	first, next, fail, suffix int32
	terminal, seen            uint16
	label                     byte
}

type trieBP []nodeBP

func (t trieBP) childBP(s int32, b byte) int32 {
	if m := t[s].branches; m != nil {
		return m[b]
	}
	if u := t[s].first; u != 0 && t[u].label == b {
		return u
	}
	return 0
}

func (t trieBP) advanceBP(s int32, b byte) int32 {
	for {
		u := t.childBP(s, b)
		if u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func replayBP(files, words [][]byte, ids, same []uint16, out []uint64, stride int) {
	capacity := 1
	for _, id := range ids {
		capacity += len(words[id-1])
	}
	t := make(trieBP, 1, capacity)
	for _, id := range ids {
		var s int32
		for _, b := range words[id-1] {
			u := t.childBP(s, b)
			if u == 0 {
				old := t[s].first
				u = int32(len(t))
				t = append(t, nodeBP{next: old, label: b})
				if old != 0 {
					if t[s].branches == nil {
						t[s].branches = new([256]int32)
						t[s].branches[t[old].label] = old
					}
					t[s].branches[b] = u
				}
				t[s].first = u
			}
			s = u
		}
		t[s].terminal = id
	}
	todo := make([]int32, 1, len(t))
	for j := 0; j < len(todo); j++ {
		s := todo[j]
		for u := t[s].first; u != 0; u = t[u].next {
			todo = append(todo, u)
			if s == 0 {
				continue
			}
			f := t.advanceBP(t[s].fail, t[u].label)
			t[u].fail = f
			if t[f].terminal == 0 {
				f = t[f].suffix
			}
			t[u].suffix = f
		}
	}
	for i, d := range files {
		stamp, left := uint16(i+1), len(ids)
		var s int32
		for _, b := range d {
			s = t.advanceBP(s, b)
			u := s
			if t[u].terminal == 0 {
				u = t[u].suffix
			}
			// A seen terminal implies its shorter suffixes are seen too.
			for u != 0 && t[u].seen != stamp {
				markBP(out[i*stride:], same, t[u].terminal)
				t[u].seen, u, left = stamp, t[u].suffix, left-1
			}
			if left == 0 {
				break
			}
		}
	}
}
