"""Check layout invariants of the current M6 DCP parser output."""
import argparse
import json
from pathlib import Path

def require(condition, message):
    if not condition:
        raise ValueError(message)

def verify(report):
    groups = {}
    for component in report["components"]:
        name = component["name"]
        branch = component["tree_path"].split("/")[2]
        group = groups.setdefault(branch, {})
        require(name not in group, f"Duplicate component in {branch}: {name}")
        group[name] = {key: component[key] for key in
                       ("header_offset", "header_size", "macho", "ranges")}
    require(set(groups) == {"DISP_INT", "DISP_EXT0", "DISP_EXT1"}, "Unexpected display branches")
    images = groups["DISP_INT"]
    require(set(images) == {"kernel", "roottask", "dcp_legacy", "dcp_trusted"}, "Unexpected components")
    require(all(group == images for group in groups.values()), "Display branches differ")
    require(len({image["macho"]["uuid"] for image in images.values()} - {None}) == 4,
            "Expected four distinct UUIDs")
    for kind in ("TEXT", "DATA"):
        intervals = sorted((image["ranges"][kind]["offset"],
                            image["ranges"][kind]["end_exclusive"])
                           for image in images.values())
        require(all(0 <= start < end <= report["size"] for start, end in intervals),
                f"{kind} exceeds bundle bounds")
        require(all(left[1] == right[0] for left, right in zip(intervals, intervals[1:])),
                f"{kind} has a gap or overlap")
        print(f"{kind}: [{intervals[0][0]:#x}, {intervals[-1][1]:#x})")
    require(report["version_strings"], "No version strings to verify")
    for entry in report["version_strings"]:
        start = entry["offset"]
        end = start + len(entry["value"].encode("ascii"))
        owners = [(name, kind) for name, image in images.items()
                  for kind, region in image["ranges"].items()
                  if region["offset"] <= start < end <= region["end_exclusive"]]
        require(len(owners) == 1, f"Ambiguous ownership at {start:#x}")
        name, kind = owners[0]
        expected = {(f"/Yggdrasill/{branch}/compartments/{name}/metadata", kind)
                    for branch in groups}
        require({(item["tree_path"], item["range"]) for item in entry["mapped_to"]} == expected,
                f"Parser attribution disagrees at {start:#x}")
        print(f"{start:#x}: {name} {kind} | {entry['value']}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    verify(json.loads(parser.parse_args().report.read_text()))
