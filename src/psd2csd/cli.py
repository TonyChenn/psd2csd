from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .csd_emitter import emit_csd
from .csd_template import load_template
from .model import OutputPaths
from .psd_parser import parse_psd_file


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
    return parser


def resolve_output_paths(out_path: Path, debug_json: Path | None, res_dir: str) -> OutputPaths:
    out_path = out_path.resolve()
    debug_json_path = debug_json.resolve() if debug_json else out_path.with_suffix(".json")

    resource_arg = Path(res_dir)
    if resource_arg.is_absolute():
        resource_dir = resource_arg
        try:
            resource_prefix = resource_dir.relative_to(out_path.parent).as_posix()
        except ValueError:
            resource_prefix = resource_dir.name
    else:
        resource_dir = (out_path.parent / resource_arg).resolve()
        resource_prefix = resource_arg.as_posix()

    return OutputPaths(
        csd_path=out_path,
        debug_json_path=debug_json_path,
        resource_dir=resource_dir,
        resource_prefix=resource_prefix,
    )


def main(argv: list[str] | None = None) -> int:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")

    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.input.exists():
        parser.error(f"Input PSD does not exist: {args.input}")
    if args.sample and not args.sample.exists():
        parser.error(f"Sample CSD does not exist: {args.sample}")

    output_paths = resolve_output_paths(args.out, args.debug_json, args.res_dir)
    output_paths.csd_path.parent.mkdir(parents=True, exist_ok=True)
    output_paths.resource_dir.mkdir(parents=True, exist_ok=True)

    parse_result = parse_psd_file(
        psd_path=args.input.resolve(),
        resource_prefix=output_paths.resource_prefix,
        resource_dir=output_paths.resource_dir,
    )
    template = load_template(args.sample.resolve() if args.sample else None)
    xml = emit_csd(
        root_node=parse_result.root,
        template=template,
        output_name=output_paths.csd_path.stem,
        used_resources=[record.asset_path for record in parse_result.exports],
    )

    output_paths.csd_path.write_text(xml, encoding="utf-8")
    output_paths.debug_json_path.write_text(
        json.dumps(parse_result.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    for warning in parse_result.warnings:
        print(f"warning: {warning}", file=sys.stderr)

    print(f"Wrote CSD: {output_paths.csd_path}")
    print(f"Wrote debug JSON: {output_paths.debug_json_path}")
    print(f"Exported resources to: {output_paths.resource_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
