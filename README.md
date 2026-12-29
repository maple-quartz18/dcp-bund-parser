# DCP BUND parser

A read-only Python 3 inspector for the decompressed Apple M6 T8152 DCP BUND layout. It locates the device tree through the region table and reports component ranges, Mach-O UUIDs, segments, and version string locations.

```sh
python3 bund_parser.py decoded-bund.bin -o result.json
python3 map_segments.py decoded-bund.bin
python3 -m unittest -v
```

The synthetic tests require no firmware. Set DCP_BUND_SAMPLE to a local decompressed fixture to run the current T8152 sample test. The repository contains no firmware images. The parser and segment mapper also accept IMG4 and IM4P files. Compressed DCP payloads use macOS libcompression. Other BUND variants have not been validated.

See [the segment map](segment-map.md) for observed offsets. End offsets are exclusive and measured from the start of the decompressed BUND. The OS log ordering check requires a unique match against the Mach-O string sizes, termination bytes, and segment padding.

See [M6 coprocessor observations](docs/m6-coprocessors.md) for on-device evidence and its scope.
