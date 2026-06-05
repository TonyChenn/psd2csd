from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .api import convert_psd_to_csd


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Convert PSD layers into a Cocos Studio CSD file.")
    parser.add_argument("input", type=Path, help="Source PSD file.")
    parser.add_argument("--sample", type=Path, help="Sample CSD file used as an output template.")
    parser.add_argument("--out", type=Path, required=True, help="Output CSD file path.")
    parser.add_argument(
        "--res-dir",
        default="res/ui",
        help="Resource directory for exported PNG files. Relative paths are resolved from the CSD output directory.",
    )
    parser.add_argument(
        "--debug-json",
        type=Path,
        help="Optional path for the debug JSON file. Defaults to the output CSD path with a .json suffix.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print a JSON result summary for easier integration with external tools.",
    )
    return parser


def build_success_payload(result: object) -> dict[str, object]:
    output_paths = result.output_paths
    parse_result = result.parse_result
    return {
        "success": True,
        "csd_path": str(output_paths.csd_path),
        "debug_json_path": str(output_paths.debug_json_path),
        "resource_dir": str(output_paths.resource_dir),
        "resource_prefix": output_paths.resource_prefix,
        "export_count": len(parse_result.exports),
        "warning_count": len(parse_result.warnings),
        "warnings": list(parse_result.warnings),
        "exported_resources": list(result.exported_resources),
    }


def main(argv: list[str] | None = None) -> int:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")

    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        result = convert_psd_to_csd(
            input_path=args.input,
            out_path=args.out,
            sample_path=args.sample,
            res_dir=args.res_dir,
            debug_json=args.debug_json,
        )
    except FileNotFoundError as exc:
        if args.json:
            print(json.dumps({"success": False, "error": str(exc)}, ensure_ascii=False))
            print(str(exc), file=sys.stderr)
            return 1
        parser.error(str(exc))
    except Exception as exc:
        if args.json:
            print(json.dumps({"success": False, "error": str(exc)}, ensure_ascii=False))
        print(str(exc), file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(build_success_payload(result), ensure_ascii=False))
        return 0

    for warning in result.parse_result.warnings:
        print(f"warning: {warning}", file=sys.stderr)

    print(f"Wrote CSD: {result.output_paths.csd_path}")
    print(f"Wrote debug JSON: {result.output_paths.debug_json_path}")
    print(f"Exported resources to: {result.output_paths.resource_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
