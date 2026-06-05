from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .csd_emitter import emit_csd
from .csd_template import load_template
from .model import OutputPaths, ParseResult
from .psd_parser import parse_psd_file


@dataclass(frozen=True)
class ConversionResult:
    output_paths: OutputPaths
    parse_result: ParseResult
    xml_text: str

    @property
    def exported_resources(self) -> list[str]:
        return [record.asset_path for record in self.parse_result.exports]


def resolve_output_paths(out_path: str | Path, debug_json: str | Path | None, res_dir: str | Path) -> OutputPaths:
    output_path = Path(out_path).resolve()
    debug_json_path = Path(debug_json).resolve() if debug_json else output_path.with_suffix(".json")

    resource_arg = Path(res_dir)
    if resource_arg.is_absolute():
        resource_dir = resource_arg
        try:
            resource_prefix = resource_dir.relative_to(output_path.parent).as_posix()
        except ValueError:
            resource_prefix = resource_dir.name
    else:
        resource_dir = (output_path.parent / resource_arg).resolve()
        resource_prefix = resource_arg.as_posix()

    return OutputPaths(
        csd_path=output_path,
        debug_json_path=debug_json_path,
        resource_dir=resource_dir,
        resource_prefix=resource_prefix,
    )


def convert_psd_to_csd(
    input_path: str | Path,
    out_path: str | Path,
    *,
    sample_path: str | Path | None = None,
    res_dir: str | Path = "res/ui",
    debug_json: str | Path | None = None,
) -> ConversionResult:
    source_psd = Path(input_path).resolve()
    if not source_psd.exists():
        raise FileNotFoundError(f"Input PSD does not exist: {source_psd}")

    template_path: Path | None = None
    if sample_path is not None:
        template_path = Path(sample_path).resolve()
        if not template_path.exists():
            raise FileNotFoundError(f"Sample CSD does not exist: {template_path}")

    output_paths = resolve_output_paths(out_path=out_path, debug_json=debug_json, res_dir=res_dir)
    output_paths.csd_path.parent.mkdir(parents=True, exist_ok=True)
    output_paths.resource_dir.mkdir(parents=True, exist_ok=True)

    parse_result = parse_psd_file(
        psd_path=source_psd,
        resource_prefix=output_paths.resource_prefix,
        resource_dir=output_paths.resource_dir,
    )
    template = load_template(template_path)
    xml_text = emit_csd(
        root_node=parse_result.root,
        template=template,
        output_name=output_paths.csd_path.stem,
        used_resources=[record.asset_path for record in parse_result.exports],
    )

    output_paths.csd_path.write_text(xml_text, encoding="utf-8")
    output_paths.debug_json_path.write_text(
        json.dumps(parse_result.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return ConversionResult(
        output_paths=output_paths,
        parse_result=parse_result,
        xml_text=xml_text,
    )
