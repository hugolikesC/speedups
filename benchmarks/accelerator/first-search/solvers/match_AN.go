package main

import (
	"bytes"
	"math/bits"
)

// The first and last pairs together identify any 2, 3 or 4 bytes.
func gramAN(b []byte, q int) uint32 {
	return uint32(b[0]) | uint32(b[1])<<8 | uint32(b[q-2])<<16 | uint32(b[q-1])<<24
}

func slotAN(v uint32, shift int) int {
	return int((v * 0x9e3779b1) >> shift)
}

type probeAN struct {
	word, offset int
}

type listAN struct {
	first, live, file, visits int
}

// Choose an anchor inside each word. Counts on the queries discourage
// shared stems. A bounded sample discourages common document fragments.
// A collision here changes the choice but cannot exclude a match.
func anchorsAN(files, words [][]byte, ids []int, q, step, shift int, freq []byte) []probeAN {
	budget := min(4096, 12*len(ids))
	for _, b := range files {
		m := min(budget, len(b)-q+1)
		for i := 0; i < m; i++ {
			h := slotAN(gramAN(b[i:], q), shift)
			if freq[h] < 248 {
				freq[h] += 8
			}
		}
		budget -= max(0, m)
		if budget == 0 {
			break
		}
	}
	for _, id := range ids {
		w := words[id]
		for i := step - 1; i <= len(w)-q; i++ {
			h := slotAN(gramAN(w[i:], q), shift)
			if freq[h] < 255 {
				freq[h]++
			}
		}
	}
	probes := make([]probeAN, len(ids)+1)
	for j, id := range ids {
		w := words[id]
		best := len(w) - q
		score := freq[slotAN(gramAN(w[best:], q), shift)]
		for i := best - 1; i >= step-1 && score > 1; i-- {
			v := freq[slotAN(gramAN(w[i:], q), shift)]
			if v < score {
				best, score = i, v
			}
		}
		probes[j+1] = probeAN{id, best}
	}
	return probes
}

func searchAN(files, words [][]byte, ids []int, out []uint64, stride, shortest int) {
	q := min(4, max(2, shortest-1))
	step := min(12, shortest-q+1, 2+(shortest-q)/2)
	shift := 32 - min(15, max(10, bits.Len(uint(16*len(ids)-1))))
	dist := make([]byte, 1<<(32-shift))
	probes := anchorsAN(files, words, ids, q, step, shift, dist)
	for i := range dist {
		dist[i] = byte(step)
	}
	group := make(map[uint32]int, len(ids))
	lists := make([]listAN, 1, len(ids)+1)
	next := make([]int, len(probes))
	first, tail := 1024, 1024
	const hit = 128
	for i := 1; i < len(probes); i++ {
		p := probes[i]
		w := words[p.word]
		first = min(first, p.offset)
		tail = min(tail, len(w)-p.offset)
		v := gramAN(w[p.offset:], q)
		g := group[v]
		if g == 0 {
			g = len(lists)
			group[v] = g
			lists = append(lists, listAN{})
		}
		next[i], lists[g].first = lists[g].first, i
		dist[slotAN(v, shift)] |= hit
		// For an anchor d positions ahead, the current gram must
		// equal the gram d positions before that anchor in its word.
		for d := 1; d < step; d++ {
			h := slotAN(gramAN(w[p.offset-d:], q), shift)
			dist[h] = dist[h]&hit | min(dist[h]&^hit, byte(d))
		}
	}
	for f, b := range files {
		if len(b) < shortest {
			continue
		}
		row := out[f*stride : (f+1)*stride]
		limit := 12 + (len(b) >> 16)
		left := len(ids)
		for pos := first; pos <= len(b)-tail && left > 0; {
			val := gramAN(b[pos:], q)
			d := dist[slotAN(val, shift)]
			at := pos
			pos += int(d &^ hit)
			if d < hit {
				continue
			}
			g := &lists[group[val]]
			if g.file != f+1 {
				g.file, g.live, g.visits = f+1, g.first, 0
			}
			if g.live == 0 {
				continue
			}
			g.visits++
			for i := g.live; i != 0; i = next[i] {
				p := probes[i]
				// An early anchor can check start zero in advance.
				// This also retires oversized words on the first visit.
				start := max(0, at-p.offset)
				w := words[p.word]
				end := start + len(w)
				if end <= len(b) {
					found := bytes.Equal(b[start:end], w)
					if !found {
						if g.visits < limit {
							continue
						}
						// Repetitive anchor. All earlier starts have
						// already been tested or safely skipped.
						found = bytes.Contains(b[start+1:], w)
					}
					if found {
						row[p.word>>6] |= 1 << uint(p.word&63)
					}
				}
				// Move each resolved query to the inactive front.
				// The fixed links let a new file restore the whole list
				// by resetting just its live head on first access.
				probes[g.live], probes[i] = probes[i], probes[g.live]
				g.live = next[g.live]
				left--
			}
			// After a burst of hits, finish a few remaining searches
			// directly. A possible match must have its anchor at pos
			// or later, even if the start of the word lies before pos.
			if left > 0 && left <= 4 && len(b)-pos > max(2048, 16*len(ids)) {
				for _, list := range lists[1:] {
					i := list.first
					if list.file == f+1 {
						i = list.live
					}
					for ; i != 0; i = next[i] {
						p := probes[i]
						if bytes.Contains(b[max(0, pos-p.offset):], words[p.word]) {
							row[p.word>>6] |= 1 << uint(p.word&63)
						}
					}
				}
				break
			}
		}
	}
}

func matchAN(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	for _, b := range files {
		total += len(b)
		longest = max(longest, len(b))
	}
	if total == 0 {
		return out
	}
	// Separate very short words so they cannot defeat longer skips.
	var small [3][8]int
	groups := [3][]int{small[0][:0], small[1][:0], small[2][:0]}
	for i, w := range words {
		if len(w) > longest {
			continue
		}
		g := 2
		if len(w) == 1 {
			g = 0
		} else if len(w) < 4 {
			g = 1
		}
		groups[g] = append(groups[g], i)
	}
	for _, ids := range groups {
		if len(ids) == 0 {
			continue
		}
		shortest, volume := 1024, 0
		for _, j := range ids {
			shortest = min(shortest, len(words[j]))
			volume += len(words[j])
		}
		if len(ids) <= 8 || int64(total)*int64(len(ids)) < int64(16384+24*volume) {
			for f, b := range files {
				if len(b) < shortest {
					continue
				}
				for _, j := range ids {
					if bytes.Contains(b, words[j]) {
						out[f*stride+(j>>6)] |= 1 << uint(j&63)
					}
				}
			}
		} else if shortest == 1 {
			var seen [256]int
			need := 0
			for _, j := range ids {
				c := words[j][0]
				if seen[c] == 0 {
					seen[c] = -1
					need++
				}
			}
			for f, b := range files {
				if len(b) == 0 {
					continue
				}
				left := need
				for _, c := range b {
					if seen[c] != 0 && seen[c] != f+1 {
						seen[c] = f + 1
						left--
						if left == 0 {
							break
						}
					}
				}
				for _, j := range ids {
					if seen[words[j][0]] == f+1 {
						out[f*stride+(j>>6)] |= 1 << uint(j&63)
					}
				}
			}
		} else {
			searchAN(files, words, ids, out, stride, shortest)
		}
	}
	return out
}
