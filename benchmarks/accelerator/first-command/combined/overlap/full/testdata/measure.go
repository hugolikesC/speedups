package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"time"
)

func main() {
	input := json.NewDecoder(os.Stdin)
	output := json.NewEncoder(os.Stdout)
	functions := [...]func(io.Reader, io.Writer) error{original, run}
	for {
		var packet struct {
			Data  []byte
			Want  []byte
			Order []int
		}
		if err := input.Decode(&packet); err == io.EOF {
			break
		} else if err != nil {
			panic(err)
		}
		times := make([]int64, len(packet.Order))
		for i, k := range packet.Order {
			fn := functions[k]
			var out bytes.Buffer
			in := bytes.NewReader(packet.Data)
			start := time.Now()
			err := fn(in, &out)
			times[i] = time.Since(start).Nanoseconds()
			if err != nil || !bytes.Equal(out.Bytes(), packet.Want) {
				panic(fmt.Sprintf("method %d returned %q (%v)", k, out.Bytes(), err))
			}
		}
		if err := output.Encode(times); err != nil {
			panic(err)
		}
	}
}
