// Go implementations of WAVE for the differential harness, behind the driver line protocol
// (harness/differential/core.py):
//
//	gomedia <implementation> <file>...
//
// prints `<index> TAB ok TAB <json>` or `<index> TAB reject TAB <message>` per file, and
// `crash` when the decoder panicked (recovered per input). The value shape is that of
// drivers/media.h. This is a separate module from drivers/go so that its dependencies stay
// apart from the other formats' drivers.
package main

import (
	"bufio"
	"bytes"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"

	"github.com/go-audio/wav"
)

type decoder func([]byte) (any, error)

var implementations = map[string]decoder{
	"go-audio/wav": decodeWAV,
}

func main() {
	decode, ok := implementations[os.Args[1]]
	if !ok {
		fmt.Fprintln(os.Stderr, "unknown implementation", os.Args[1])
		os.Exit(2)
	}
	out := bufio.NewWriter(os.Stdout)
	for index, path := range os.Args[2:] {
		data, err := os.ReadFile(path)
		var line string
		if err != nil {
			line = fmt.Sprintf("%d\treject\tcannot read file", index)
		} else {
			line = run(index, decode, data)
		}
		out.WriteString(line + "\n")
		out.Flush()
	}
}

func run(index int, decode decoder, data []byte) (line string) {
	defer func() {
		if r := recover(); r != nil {
			line = fmt.Sprintf("%d\tcrash\tgo panic: %s", index, clean(fmt.Sprint(r)))
		}
	}()
	value, err := decode(data)
	if err != nil {
		return fmt.Sprintf("%d\treject\t%s", index, clean(err.Error()))
	}
	encoded, err := json.Marshal(value)
	if err != nil {
		return fmt.Sprintf("%d\tcrash\tjson: %s", index, clean(err.Error()))
	}
	return fmt.Sprintf("%d\tok\t%s", index, encoded)
}

func clean(text string) string {
	text = strings.NewReplacer("\t", " ", "\n", " ").Replace(text)
	if len(text) > 300 {
		text = text[:300]
	}
	return text
}

// decodeWAV reads a file with go-audio/wav's FullPCMBuffer. The package decodes integer PCM
// of 8, 16, 24 and 32 bits; it returns 8-bit samples unsigned, as stored (its documented
// behaviour), so 128 is subtracted. Samples are reported left-justified in int32. The format
// is not interpreted by the package: format tags other than PCM (1), and
// WAVE_FORMAT_EXTENSIBLE (0xFFFE) whose SubFormat is not PCM, are rejected here rather than
// decoded as integers.
func decodeWAV(data []byte) (any, error) {
	decoder := wav.NewDecoder(bytes.NewReader(data))
	if !decoder.IsValidFile() {
		if err := decoder.Err(); err != nil {
			return nil, err
		}
		return nil, errors.New("not a valid WAVE file")
	}
	if decoder.WavAudioFormat != 1 && decoder.WavAudioFormat != 0xFFFE {
		return nil, fmt.Errorf("format tag %#x: go-audio/wav decodes integer PCM only",
			decoder.WavAudioFormat)
	}
	if decoder.WavAudioFormat == 0xFFFE {
		if sub, ok := extensibleSubFormat(data); !ok || sub != 1 {
			return nil, fmt.Errorf("SubFormat %#x: go-audio/wav decodes integer PCM only", sub)
		}
	}
	buffer, err := decoder.FullPCMBuffer()
	if err != nil {
		return nil, err
	}
	bits := int(decoder.BitDepth)
	channels := int(decoder.NumChans)
	frames := len(buffer.Data) / channels
	samples := make([]byte, 0, frames*channels*4)
	for _, value := range buffer.Data[:frames*channels] {
		if bits == 8 {
			value -= 128
		}
		samples = binary.LittleEndian.AppendUint32(samples, uint32(int32(value)<<(32-bits)))
	}
	return map[string]any{"channels": channels, "rate": int(decoder.SampleRate), "bits": bits,
		"format": "pcm", "frames": frames, "s32": hex.EncodeToString(samples)}, nil
}

// extensibleSubFormat is the format code in the first two bytes of the SubFormat GUID of a
// WAVE_FORMAT_EXTENSIBLE fmt chunk (offset 24 of the chunk's data).
func extensibleSubFormat(data []byte) (uint16, bool) {
	if len(data) < 12 || string(data[0:4]) != "RIFF" || string(data[8:12]) != "WAVE" {
		return 0, false
	}
	for at := 12; at+8 <= len(data); {
		size := int(binary.LittleEndian.Uint32(data[at+4 : at+8]))
		if string(data[at:at+4]) == "fmt " {
			if size < 26 || at+8+26 > len(data) {
				return 0, false
			}
			return binary.LittleEndian.Uint16(data[at+8+24 : at+8+26]), true
		}
		at += 8 + size + size%2
		if size < 0 || at < 0 {
			return 0, false
		}
	}
	return 0, false
}
