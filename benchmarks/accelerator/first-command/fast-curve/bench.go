//go:build speedups_study

// Compare reader and arithmetic changes using exact same input bytes.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"math/big"
	"os"
	"runtime"
	"testing"
	"time"
)

type job struct {
	Label string
	Data  string
	Want  string
	Order []int
}

func evaluate(mode int, data []byte) *big.Int {
	if mode == 3 {
		result, err := Sum(data)
		if err != nil {
			panic(err)
		}
		return result
	}
	if len(data) < 1 || len(data) > MaxBytes {
		panic("bad study data")
	}
	var p problem
	var v *node
	var ok bool
	if mode == 2 {
		p, v, ok = decodeSimple(data)
	}
	if !ok {
		var err error
		p, v, err = decodeGeneral(data)
		if err != nil {
			panic(err)
		}
	}
	if mode == 1 {
		return integrate(&p, v)
	}
	return p.sum(v)
}

var sink *big.Int

func execute(q job, mode string) []int64 {
	data := []byte(q.Data)
	values := make([]int64, len(q.Order))
	for i, method := range q.Order {
		switch mode {
		case "time":
			t := time.Now()
			sink = evaluate(method, data)
			values[i] = time.Since(t).Nanoseconds()
		case "alloc":
			values[i] = int64(testing.AllocsPerRun(12, func() { sink = evaluate(method, data) }))
		case "check":
			sink = evaluate(method, data)
		default:
			panic(mode)
		}
		if sink.String() != q.Want {
			panic(fmt.Sprintf("wrong total on %s with method %d", q.Label, method))
		}
	}
	if mode == "check" {
		// Explicitly test both the ordinary and escaped input paths.
		compact := new(bytes.Buffer)
		if err := json.Compact(compact, data); err != nil {
			panic(err)
		}
		if _, _, ok := decodeSimple(compact.Bytes()); !ok {
			panic("unrecognized simple input " + q.Label)
		}
		escaped := bytes.ReplaceAll(data, []byte(`"x"`), []byte(`"\u0078"`))
		escaped = bytes.ReplaceAll(escaped, []byte(`"if"`), []byte(`"\u0069f"`))
		if result, err := Sum(escaped); err != nil || result.String() != q.Want {
			panic(q.Label + " escape")
		}
	}
	return values
}

func main() {
	runtime.GOMAXPROCS(1)
	if len(os.Args) != 2 {
		panic("expect time, alloc or check")
	}
	mode := os.Args[1]
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 65536), 524288)
	w := bufio.NewWriter(os.Stdout)
	enc := json.NewEncoder(w)
	count := 0
	for scanner.Scan() {
		var q job
		if err := json.Unmarshal(scanner.Bytes(), &q); err != nil {
			panic(err)
		}
		values := execute(q, mode)
		if mode != "check" {
			if err := enc.Encode(values); err != nil {
				panic(err)
			}
		}
		count++
	}
	if err := scanner.Err(); err != nil {
		panic(err)
	}
	if err := enc.Encode(count); err != nil {
		panic(err)
	}
	if err := w.Flush(); err != nil {
		panic(err)
	}
}
