// Transport and expected-value checks are outside each clock interval.
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"math/big"
	"os"
	"speedups.local/first/formula"
	"time"
)

func main() {
	read := json.NewDecoder(os.Stdin)
	for {
		var job struct {
			Name   string
			Method string
			Source string
			Params map[string]int64
		}
		if err := read.Decode(&job); err != nil {
			if err == io.EOF {
				return
			}
			panic(err)
		}
		var value *big.Int
		var err error
		var start time.Time
		if job.Method == "compiled" {
			f := experts[job.Name]
			start = time.Now()
			value = f(job.Params)
		} else if job.Method == "packet" {
			start = time.Now()
			value, err = formula.Sum(job.Source, job.Params)
		} else {
			panic("bad method")
		}
		elapsed := time.Since(start).Nanoseconds()
		if err != nil {
			panic(err)
		}
		fmt.Println(elapsed, value)
	}
}
