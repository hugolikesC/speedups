package main

import "bytes"

// Equal words share a search. A link is the next original bit index
// plus one, so zero terminates a chain even for the first request.
type batchAM struct {
	files, words [][]byte
	out          []uint64
	links        []uint16
	stride       int
}

func (b *batchAM) setAM(row []uint64, j int) {
	for j >= 0 {
		row[j>>6] |= uint64(1) << (j & 63)
		j = int(b.links[j]) - 1
	}
}

// A lookup key is exact for pairs. Four-byte windows use a 16-bit
// index. Collisions only shorten skips or add candidates to verify.
func keyAM(s []byte, width int) uint16 {
	if width == 2 {
		return uint16(s[0]) | uint16(s[1])<<8
	}
	_ = s[3]
	v := uint32(s[0]) | uint32(s[1])<<8 | uint32(s[2])<<16 | uint32(s[3])<<24
	return uint16((v * 0x9e3779b1) >> 16)
}

type anchorAM struct {
	id, offset, next uint16
	// Only the head of each chain stores per-document state.
	file  uint16
	tries uint8
}

const terminalAM uint8 = 128

// Choose one window per word. Penalize windows common in a small
// document sample or already chosen by other words. The sample only
// affects where we check, never whether a match is accepted.
func (b *batchAM) planAM(ids []int, width, step int, table []uint8, head []uint16, anchors []anchorAM) int {
	remaining := 2048
	for _, file := range b.files {
		count := min(max(0, len(file)-width+1), remaining)
		for i := 0; i < count; i++ {
			h := keyAM(file[i:], width)
			table[h] = min(table[h], 254) + 1
		}
		remaining -= count
		if remaining == 0 {
			break
		}
	}

	buckets := 0
	for i, j := range ids {
		word := b.words[j]
		offset := len(word) - width
		key := keyAM(word[offset:], width)
		for k := offset - 1; k >= step-1 && table[key] > 0; k-- {
			h := keyAM(word[k:], width)
			if table[h] < table[key] {
				offset, key = k, h
			}
		}
		table[key] = min(table[key], 254) + 1
		if head[key] == 0 {
			buckets++
		}
		anchors[i+1] = anchorAM{id: uint16(j), offset: uint16(offset), next: head[key]}
		head[key] = uint16(i + 1)
	}

	// If a match has its anchor s positions ahead, 0<s<step, the
	// current window occurs at offset-s. Store the largest step-s
	// over those windows, giving a safe shift even on a terminal hit.
	clear(table)
	for _, a := range anchors[1:] {
		w := b.words[a.id]
		end := int(a.offset)
		for s := 1; s < step; s++ {
			h := keyAM(w[end-s:], width)
			table[h] = (table[h] & terminalAM) | max(table[h]&127, uint8(step-s))
		}
		table[keyAM(w[end:], width)] |= terminalAM
	}
	return buckets
}

// A hot window must not repeatedly compare a whole chain of words.
// On its eighth visit finish unresolved candidates with a single
// exact search of the remaining suffix, then retire the bucket.
func (b *batchAM) verifyAM(file []byte, row []uint64, tag uint16, i int, anchors []anchorAM, first uint16) bool {
	state := &anchors[first]
	if state.file != tag {
		state.file, state.tries = tag, 8
	} else if state.tries == 0 {
		return false
	}
	state.tries--
	done := true
	for k := first; k != 0; k = anchors[k].next {
		a := anchors[k]
		j := int(a.id)
		if row[j>>6]&(uint64(1)<<(j&63)) != 0 {
			continue
		}
		word := b.words[j]
		start := i - int(a.offset)
		if len(word) > len(file) || start+len(word) > len(file) {
			continue
		}
		var found bool
		if state.tries == 0 {
			found = bytes.Contains(file[max(start, 0):], word)
		} else {
			found = start >= 0 && bytes.Equal(file[start:start+len(word)], word)
			done = done && found
		}
		if found {
			b.setAM(row, j)
		}
	}
	if done {
		state.tries = 0
	}
	return done
}

func (b *batchAM) scanAM(ids []int, width int, volume int) {
	if len(ids) == 0 {
		return
	}
	if len(ids) <= 12 || int64(volume)*int64(len(ids)) < 128<<10 {
		for f, file := range b.files {
			if len(file) == 0 {
				continue
			}
			for _, j := range ids {
				if bytes.Contains(file, b.words[j]) {
					b.setAM(b.out[f*b.stride:], j)
				}
			}
		}
		return
	}
	if width == 1 {
		var seen [256]uint16
		for f, file := range b.files {
			tag := uint16(f + 1)
			for _, v := range file {
				seen[v] = tag
			}
			for _, j := range ids {
				if seen[b.words[j][0]] == tag {
					b.setAM(b.out[f*b.stride:], j)
				}
			}
		}
		return
	}
	shortest, longest := 1024, 0
	for _, j := range ids {
		shortest = min(shortest, len(b.words[j]))
		longest = max(longest, len(b.words[j]))
	}
	step := min(shortest-width+1, 64)
	// Leave some choice of anchor even for the shortest long word.
	step -= step / 8
	table := make([]uint8, 1<<16)
	head := make([]uint16, 1<<16)
	anchors := make([]anchorAM, len(ids)+1)
	buckets := b.planAM(ids, width, step, table, head, anchors)
	for f, file := range b.files {
		if len(file) < shortest {
			continue
		}
		// For an exactly periodic file every match has a start in
		// its first period. Verify the full period before trimming.
		if len(file) > 4096 {
			if p := bytes.Index(file[1:161], file[:32]) + 1; p > 0 && bytes.Equal(file[p:], file[:len(file)-p]) {
				file = file[:longest+p-1]
			}
		}
		row := b.out[f*b.stride:][:b.stride]
		pending := buckets
		for i := step - 1; i <= len(file)-width; {
			h := keyAM(file[i:], width)
			entry := table[h]
			if entry&terminalAM != 0 && b.verifyAM(file, row, uint16(f+1), i, anchors, head[h]) {
				pending--
				if pending == 0 {
					break
				}
			}
			i += step - int(entry&127)
		}
	}
}

func matchAM(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) >> 6
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	for _, file := range files {
		total += len(file)
		longest = max(longest, len(file))
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) < 128<<10 {
		for f, file := range files {
			if len(file) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(file, w) {
					out[f*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}

	b := batchAM{files: files, words: words, out: out, links: make([]uint16, len(words)), stride: stride}
	unique := make(map[string]int, len(words))
	var one, short, medium, long []int
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		if k, ok := unique[string(w)]; ok {
			b.links[j], b.links[k] = b.links[k], uint16(j+1)
			continue
		}
		unique[string(w)] = j
		switch {
		case len(w) == 1:
			one = append(one, j)
		case len(w) <= 4:
			short = append(short, j)
		case len(w) <= 7:
			medium = append(medium, j)
		default:
			long = append(long, j)
		}
	}
	// A few short outliers should not shorten the entire long-word scan.
	if len(medium) <= 4 && len(long) > 12 {
		short = append(short, medium...)
	} else {
		long = append(long, medium...)
	}
	b.scanAM(one, 1, total)
	b.scanAM(short, 2, total)
	b.scanAM(long, 4, total)
	return out
}
