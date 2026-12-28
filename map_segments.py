"""Map configured Mach-O segments to BUND regions for the current DCP layout."""
import argparse
import struct
from pathlib import Path

from bund_parser import parse
from img4_input import read_bundle

KEYS = {
    "__TEXT": "TEXT", "__DATA": "DATA", "__DATA_CONST": "DATA_CONST",
    "__DATA_SHARED_RW": "DATA_SHARED_RW", "APPCONFIG": "APPCONFIG",
    "METADATA": "METADATA",
}


def log_ranges(data, region, specs):
    from itertools import permutations
    lo, hi = region
    valid = []
    for ordering in permutations(specs):
        cursor = lo
        ranges = {}
        for name, size, used in ordering:
            end = cursor + size
            if not 0 < used <= size or end > hi or data[cursor + used - 1] or any(data[cursor + used:end]):
                break
            ranges[name] = (cursor, end)
            cursor = end
        else:
            if cursor == hi:
                valid.append(ranges)
    return valid[0] if len(valid) == 1 else {}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    data = read_bundle(cli.parse_args().input)
    report = parse(data)
    regions = []
    for index in range(struct.unpack_from("<I", data, 0x14)[0]):
        entry = 0x270 + index * 24
        start, size, _, tag = struct.unpack_from("<QQI4s", data, entry)
        if size:
            regions.append((start, start + size, tag[::-1].decode("ascii"), entry))
    logs = {}
    selected = [c for c in report["components"] if "/DISP_INT/" in c["tree_path"]]
    specs = []
    for component in selected:
        cursor = component["header_offset"] + 32
        for _ in range(struct.unpack_from("<I", data, cursor - 16)[0]):
            command, length = struct.unpack_from("<II", data, cursor)
            if (command == 0x19 and length >= 152
                    and data[cursor+8:cursor+24].rstrip(bytes(1)) == b"__OS_LOG"
                    and data[cursor+72:cursor+88].rstrip(bytes(1)) == b"__string"):
                size = struct.unpack_from("<Q", data, cursor+48)[0]
                used = struct.unpack_from("<Q", data, cursor+112)[0]
                specs.append((component["name"], size, used))
            cursor += length
    oslg = [(start, end, entry) for start, end, tag, entry in regions if tag == "oslg"]
    if len(oslg) == 1 and len(specs) == 2:
        start, end, entry = oslg[0]
        logs = log_ranges(data, (start, end), specs)
    print("| Component | Segment | Mach-O fileoff + size | BUND range | Table entry |")
    print("|---|---|---|---|---|")
    for component in report["components"]:
        if "/DISP_INT/" not in component["tree_path"]:
            continue
        for segment in component["macho"]["segments"]:
            name = segment["name"]
            size = segment["filesize"]
            configured = component["ranges"].get(KEYS.get(name))
            interval = "—"
            if not size:
                match = "No file bytes"
            elif configured and size <= configured["size"]:
                start = configured["offset"]
                end = start + size
                interval = f"[{start:#x}, {end:#x})"
                matches = [f"{tag} @ {entry:#x}" for lo, hi, tag, entry in regions
                           if lo <= start < end <= hi]
                match = ", ".join(matches) if len(matches) == 1 else "Unresolved"
            elif name == "__OS_LOG":
                bounds = logs.get(component["name"])
                if bounds:
                    interval = f"[{bounds[0]:#x}, {bounds[1]:#x})"
                    match = f"oslg @ {entry:#x}"
                else:
                    match = "Unresolved OS log range"
            else:
                match = "Unresolved"
            print(f"| {component['name']} | {name} | {segment['fileoff']:#x} + {size:#x} | {interval} | {match} |")


if __name__ == "__main__":
    main()
