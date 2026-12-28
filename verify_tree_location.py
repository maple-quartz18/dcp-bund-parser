"""Locate the configuration tree from the region table of the T8152 DCP sample."""
import argparse
from pathlib import Path

from bund_parser import parse


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    data = cli.parse_args().input.read_bytes()
    report = parse(data)
    region = report["configuration_region"]
    print(f"ubdl: {region}")
    print(f"Configuration tree: [{report['tree_offset']:#x}, {report['tree_end']:#x})")
