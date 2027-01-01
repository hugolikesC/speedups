package main

import "bytes"

// Terms are numbered from one so a zero link ends a list.
type termBD struct {
	word            []byte
	offset          int
	next, duplicate uint16
	file, misses    uint16
}

type bucketBD struct {
	first           uint16
	frequency, keep uint8
}

// Direct byte and byte-pair indices for short terms. The four-byte
// projection only chooses a bucket. Every hit needs a full comparison.
func tagBD(s []byte, width int) uint16 {
	if width == 4 {
		_ = s[3]
		x := uint32(s[0]) | uint32(s[1])<<8 | uint32(s[2])<<16 | uint32(s[3])<<24
		return uint16(x * 2654435761 >> 16)
	}
	if width == 2 {
		return uint16(s[0]) | uint16(s[1])<<8
	}
	return uint16(s[0])
}

func markBD(row []uint64, terms []termBD, id uint16) {
	for id != 0 {
		bit := id - 1
		row[bit>>6] |= uint64(1) << (bit & 63)
		id = terms[id].duplicate
	}
}

func indexBD(files [][]byte, size int, terms []termBD, ids []uint16, width, reach int) ([]bucketBD, int) {
	count := 65536
	if width == 1 {
		count = 256
	}
	table := make([]bucketBD, count)
	// Sample only to rank possible anchors. Sampling errors cannot
	// exclude terms. Prefer tags that have attracted few other words.
	if width > 1 {
		step := max(7, (size>>14)|1)
		for _, f := range files {
			for i := 0; i <= len(f)-width; i += step {
				b := &table[tagBD(f[i:], width)]
				if b.frequency < 255 {
					b.frequency++
				}
			}
		}
	}
	for _, id := range ids {
		t := &terms[id]
		at := len(t.word) - width
		best := &table[tagBD(t.word[at:], width)]
		for i := at - 1; i >= reach && best.frequency != 0; i-- {
			b := &table[tagBD(t.word[i:], width)]
			if b.frequency < best.frequency {
				best, at = b, i
			}
		}
		// For a frequent shared suffix, give up some skipping if a
		// much rarer anchor is available near the start. Shortening
		// reach preserves the offsets selected for earlier terms.
		if best.frequency >= 8 {
			for i := reach - 1; i >= 0; i-- {
				b := &table[tagBD(t.word[i:], width)]
				if int(b.frequency)*4 < int(best.frequency) {
					best, at, reach = b, i, i
					break
				}
			}
		}
		if best.frequency < 255 {
			best.frequency++
		}
		t.offset, t.next, best.first = at, best.first, id
	}
	// If a match has its anchor d bytes ahead, the current tag must
	// occur d bytes before that anchor in the word. Collisions can only
	// shorten the safe shift, which is reach+1 minus the largest keep.
	for _, id := range ids {
		t := &terms[id]
		for d := 1; d <= reach; d++ {
			b := &table[tagBD(t.word[t.offset-d:], width)]
			b.keep = max(b.keep, uint8(reach+1-d))
		}
	}
	return table, reach
}

// Unlink each resolved term for the rest of this document. Restoring
// links backwards costs only one operation per removal, even when the
// next file is tiny and the index is large.
type removalBD struct {
	link *uint16
	id   uint16
}

// removed starts empty with one slot per distinct term in this pass.
func searchBD(file []byte, row []uint64, stamp uint16, terms []termBD,
	table []bucketBD, width, reach int, removed []removalBD) {
	// Allow more incidental tag collisions on larger inputs.
	limit := uint16(8 + len(file)/4096)
	for pos := reach; pos <= len(file)-width; pos++ {
		bucket := &table[tagBD(file[pos:], width)]
		anchor := pos
		if reach != 0 {
			pos += reach - int(bucket.keep)
		}
		if bucket.first == 0 {
			continue
		}
		for link := &bucket.first; *link != 0; {
			id := *link
			t := &terms[id]
			start := anchor - t.offset
			last := len(file) - len(t.word)
			if last >= 0 && start <= last {
				hit := start >= 0 && bytes.Equal(file[start:start+len(t.word)], t.word)
				if !hit {
					if t.file != stamp {
						t.file, t.misses = stamp, 0
					}
					t.misses++
					if t.misses < limit {
						link = &t.next
						continue
					}
					// A repetitive or unlucky anchor gets one ordinary
					// search of the still untested suffix.
					hit = bytes.Contains(file[max(0, start+1):], t.word)
				}
				if hit {
					markBD(row, terms, id)
				}
			}
			removed = append(removed, removalBD{link, id})
			*link = t.next
		}
		if len(removed) == cap(removed) {
			break
		}
	}
	for i := len(removed) - 1; i >= 0; i-- {
		change := removed[i]
		*change.link = change.id
	}
}

// At the input limits the result occupies 8 MiB and all three bucket
// arrays together use 513 KiB. Other storage scales with the search terms.
func matchBD(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	size, longest := 0, 0
	if len(words) > 12 {
		for _, f := range files {
			size += len(f)
			longest = max(longest, len(f))
		}
		if size == 0 {
			return out
		}
	}
	// Avoid a full table when the direct search would inspect at most
	// about a table's worth of data, or there are only a few terms.
	if len(words) <= 12 || size <= (256<<10)/len(words) {
		for i, f := range files {
			if len(f) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(f, w) {
					out[i*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}

	// Separate passes keep terms shorter than four bytes from
	// reducing the skip distance for the four-byte anchors.
	terms := make([]termBD, len(words)+1)
	seen := make(map[string]uint16, len(words))
	var groups [3][]uint16
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if head := seen[string(w)]; head != 0 {
			terms[id].duplicate, terms[head].duplicate = terms[head].duplicate, id
			continue
		}
		seen[string(w)] = id
		terms[id].word = w
		group := 0
		if len(w) >= 4 {
			group = 2
		} else if len(w) >= 2 {
			group = 1
		}
		groups[group] = append(groups[group], id)
	}

	for group, ids := range groups {
		if len(ids) == 0 {
			continue
		}
		if len(ids) <= 12 {
			for i, f := range files {
				row := out[i*stride : (i+1)*stride]
				for _, id := range ids {
					if bytes.Contains(f, terms[id].word) {
						markBD(row, terms, id)
					}
				}
			}
			continue
		}
		width := 1 << group
		shortest := longest
		for _, id := range ids {
			shortest = min(shortest, len(terms[id].word))
		}
		// Reserve up to half the available positions for shifting.
		// The rest allow the anchor to move away from shared suffixes.
		reach := min(31, (shortest-width)/2)
		table, reach := indexBD(files, size, terms, ids, width, reach)
		removed := make([]removalBD, 0, len(ids))
		for i, f := range files {
			if len(f) >= shortest {
				searchBD(f, out[i*stride:(i+1)*stride], uint16(i+1), terms, table, width, reach, removed)
			}
		}
	}
	return out
}
