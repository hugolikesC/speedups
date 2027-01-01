package main

// Beyond 256 terms some first bytes must repeat. Use that count as a
// rough threshold for sharing prefixes in a trie. Smaller batches keep
// the strided matcher without inspecting any words or documents.
func chooseD(files, words [][]byte) int {
	if len(words) > 256 {
		return 1
	}
	return 0
}
