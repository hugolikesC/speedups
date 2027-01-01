// Compare selectors on the known jobs, with no search performed here.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"runtime"
	"slices"
	"time"
)

type rule func([][]byte, [][]byte) int

func simple(files, words [][]byte) int {
	if len(words) >= 256 {
		return 1
	}
	return 0
}
func fixed0(files, words [][]byte) int { return 0 }
func fixed1(files, words [][]byte) int { return 1 }
func fixed2(files, words [][]byte) int { return 2 }

var rules = []rule{simple, fixed0, fixed1, fixed2, chooseD, chooseG, chooseR, chooseV, chooseAA, chooseAE, chooseAM, chooseAN, chooseAS, chooseAY, chooseBD, chooseBH, chooseBJ, chooseBO, chooseBP, chooseBQ, chooseBT, chooseBU, chooseBW, chooseBY, chooseCI, chooseCJ, chooseCO, chooseCR}
var labels = []string{"Simple", "Stride", "Trie", "Pairs", "D", "G", "R", "V", "AA", "AE", "AM", "AN", "AS", "AY", "BD", "BH", "BJ", "BO", "BP", "BQ", "BT", "BU", "BW", "BY", "CI", "CJ", "CO", "CR"}

type request struct {
	Files, Words [][]byte
	Order        []int
}

func duplicate(v [][]byte) [][]byte {
	a := make([][]byte, len(v))
	for i, s := range v {
		a[i] = bytes.Clone(s)
	}
	return a
}
func check(q *request, fn rule) (choice int) {
	defer func() {
		if recover() != nil {
			choice = -1
		}
	}()
	f, w := duplicate(q.Files), duplicate(q.Words)
	a := fn(f, w)
	if a < 0 || a > 2 || fn(f, w) != a || !slices.EqualFunc(f, q.Files, bytes.Equal) || !slices.EqualFunc(w, q.Words, bytes.Equal) {
		return -1
	}
	return a
}
func main() {
	runtime.GOMAXPROCS(1)
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 64<<10), 64<<20)
	enc := json.NewEncoder(os.Stdout)
	put := func(x any) {
		if err := enc.Encode(x); err != nil {
			panic(err)
		}
	}
	put(labels)
	count := 0
	for scanner.Scan() {
		var q request
		if err := json.Unmarshal(scanner.Bytes(), &q); err != nil {
			panic(err)
		}
		options := make([]int, len(rules))
		for i, fn := range rules {
			options[i] = check(&q, fn)
		}
		elapsed := make([]int64, len(q.Order))
		for i, k := range q.Order {
			if options[k] == -1 {
				continue
			}
			fn := rules[k]
			start := time.Now()
			pick := fn(q.Files, q.Words)
			elapsed[i] = time.Since(start).Nanoseconds()
			if pick != options[k] {
				options[k] = -1
			}
		}
		put([]any{options, elapsed})
		count++
	}
	if err := scanner.Err(); err != nil {
		panic(err)
	}
	put(count)
	fmt.Fprintln(os.Stderr, "Checked", count, "selector inputs")
}
