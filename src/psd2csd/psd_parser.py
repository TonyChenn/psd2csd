from __future__ import annotations
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .model import Color, ExportRecord, ParseResult, Rect, SceneNode
from .naming import ParsedLayerName, parse_layer_name, sanitize_filename


RenderableExporter = Callable[[Any, str], str]

CONTAINER_TYPES = {"scrollview"}
IMAGE_NODE_TYPES = {"sprite", "image", "button", "toggle"}


@dataclass
class ExportContext:
    exporter: RenderableExporter
    exports: list[ExportRecord]
    warnings: list[str]


def parse_psd_file(psd_path: Path, resource_prefix: str, resource_dir: Path) -> ParseResult:
    try:
        from psd_tools import PSDImage
    except ImportError as exc:
        raise RuntimeError(
            "psd-tools is required. Install dependencies before running the converter."
        ) from exc

    psd = PSDImage.open(psd_path)

    def export_layer(layer: Any, asset_name: str) -> str:
        image = None
        topil = getattr(layer, "topil", None)
        if callable(topil):
            image = topil()
        if image is None:
            composite = getattr(layer, "composite", None)
            if callable(composite):
                image = composite()
        if image is None:
            raise RuntimeError(f"Unable to render layer '{get_layer_name(layer)}'.")

        file_name = f"{asset_name}.png"
        output_path = resource_dir / file_name
        output_path.parent.mkdir(parents=True, exist_ok=True)
        image.save(output_path)
        return join_resource_path(resource_prefix, file_name)

    root_children = list(iter_layer_children(psd))
    canvas_width = float(getattr(psd, "width"))
    canvas_height = float(getattr(psd, "height"))
    return build_scene_from_layers(
        layers=root_children,
        canvas_size=(canvas_width, canvas_height),
        root_name=psd_path.stem,
        exporter=export_layer,
    )


def build_scene_from_layers(
    layers: Iterable[Any],
    canvas_size: tuple[float, float],
    root_name: str,
    exporter: RenderableExporter,
) -> ParseResult:
    root = SceneNode(
        node_type="root",
        name=root_name,
        frame=Rect(x=0.0, y=0.0, width=canvas_size[0], height=canvas_size[1]),
        source_name=root_name,
    )
    context = ExportContext(exporter=exporter, exports=[], warnings=[])

    for layer in layers:
        root.children.extend(collect_named_nodes(layer, parent_frame=root.frame, context=context))
    assign_z_orders(root.children)

    return ParseResult(root=root, exports=context.exports, warnings=context.warnings)


def collect_named_nodes(
    layer: Any,
    parent_frame: Rect,
    context: ExportContext,
) -> list[SceneNode]:
    parsed = parse_layer_name(get_layer_name(layer))
    if not is_layer_visible(layer) and parsed is None:
        return []

    if parsed is None:
        descendants: list[SceneNode] = []
        for child in iter_layer_children(layer):
            descendants.extend(collect_named_nodes(child, parent_frame=parent_frame, context=context))
        return descendants

    frame = get_layer_frame(layer)
    node = SceneNode(
        node_type=parsed.node_type,
        name=parsed.node_name,
        frame=frame,
        visible=True,
        opacity=get_layer_opacity(layer),
        source_name=get_layer_name(layer),
    )

    if node.node_type == "text":
        node.text = extract_text(layer)
        node.font_size = extract_font_size(layer)
        node.text_line_count = extract_text_line_count(layer)
        node.text_color = extract_text_color(layer)

    named_children: list[SceneNode] = []
    for child in iter_layer_children(layer):
        named_children.extend(collect_named_nodes(child, parent_frame=frame, context=context))
    assign_z_orders(named_children)
    node.children.extend(named_children)

    if should_export_pixels(layer, node.node_type, named_children):
        asset_name = create_asset_basename(parsed)
        node.asset_path = context.exporter(layer, asset_name)
        context.exports.append(
            ExportRecord(
                node_name=node.name,
                layer_name=node.source_name or node.name,
                asset_path=node.asset_path,
            )
        )

    return [node]


def assign_z_orders(nodes: list[SceneNode]) -> None:
    for index, node in enumerate(nodes):
        node.z_order = index


def should_export_pixels(layer: Any, node_type: str, named_children: list[SceneNode]) -> bool:
    if node_type in CONTAINER_TYPES or node_type == "text":
        return False
    if named_children:
        return False
    return has_renderable_pixels(layer) and node_type in IMAGE_NODE_TYPES


def create_asset_basename(parsed: ParsedLayerName) -> str:
    return sanitize_filename(f"{parsed.node_type}_{parsed.node_name}")


def join_resource_path(prefix: str, file_name: str) -> str:
    if not prefix:
        return file_name
    return f"{prefix.rstrip('/')}/{file_name}"


def get_layer_name(layer: Any) -> str:
    return str(getattr(layer, "name", ""))


def is_layer_visible(layer: Any) -> bool:
    return bool(getattr(layer, "visible", True))


def get_layer_opacity(layer: Any) -> int:
    opacity = getattr(layer, "opacity", 255)
    try:
        return max(0, min(255, int(opacity)))
    except (TypeError, ValueError):
        return 255


def get_layer_frame(layer: Any) -> Rect:
    bbox = getattr(layer, "bbox", None)
    if bbox is None:
        left = float(getattr(layer, "left", 0))
        top = float(getattr(layer, "top", 0))
        width = float(getattr(layer, "width", 0))
        height = float(getattr(layer, "height", 0))
        return Rect(x=left, y=top, width=width, height=height)

    left, top, right, bottom = bbox
    return Rect(
        x=float(left),
        y=float(top),
        width=max(0.0, float(right) - float(left)),
        height=max(0.0, float(bottom) - float(top)),
    )


def iter_layer_children(layer: Any) -> Iterable[Any]:
    children = getattr(layer, "layers", None)
    if children is not None:
        return children

    if hasattr(layer, "__iter__") and not isinstance(layer, (str, bytes)):
        try:
            return list(layer)
        except TypeError:
            return []
    return []


def has_renderable_pixels(layer: Any) -> bool:
    return callable(getattr(layer, "topil", None)) or callable(getattr(layer, "composite", None))


def extract_text(layer: Any) -> str:
    text = getattr(layer, "text", None)
    if isinstance(text, str):
        return normalize_text_value(text)
    if text is not None and hasattr(text, "value"):
        value = getattr(text, "value", "")
        if isinstance(value, str):
            return normalize_text_value(value)
    return ""


def normalize_text_value(value: str) -> str:
    return value.replace("\r\n", "\n").replace("\r", "\n")


def extract_font_size(layer: Any) -> float | None:
    for attribute in ("font_size", "size"):
        value = getattr(layer, attribute, None)
        numeric = to_float_or_none(value)
        if numeric is not None:
            return numeric
    style_data = get_primary_style_data(layer)
    value = style_data.get("FontSize")
    numeric = to_float_or_none(value)
    if numeric is not None:
        return numeric
    if extract_text(layer):
        return 24.0
    return None


def extract_text_line_count(layer: Any) -> int | None:
    text = extract_text(layer)
    if not text:
        return None

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line for line in normalized.split("\n") if line != ""]
    if not lines:
        return None
    return len(lines)


def extract_text_color(layer: Any) -> Color | None:
    style_data = get_primary_style_data(layer)
    fill_color = style_data.get("FillColor")
    if has_get(fill_color):
        values = fill_color.get("Values")
        values_list = coerce_sequence(values)
        if len(values_list) >= 4:
            return Color(
                a=to_color_channel(values_list[0]),
                r=to_color_channel(values_list[1]),
                g=to_color_channel(values_list[2]),
                b=to_color_channel(values_list[3]),
            )

    if extract_text(layer):
        return Color(a=255, r=0, g=0, b=0)
    return None


def get_primary_style_data(layer: Any) -> dict[str, Any]:
    engine_dict = getattr(layer, "engine_dict", None)
    if not has_get(engine_dict):
        return {}

    style_run = engine_dict.get("StyleRun")
    if not has_get(style_run):
        return {}

    run_array = style_run.get("RunArray")
    for run in coerce_sequence(run_array):
        if not has_get(run):
            continue
        style_sheet = run.get("StyleSheet")
        if not has_get(style_sheet):
            continue
        style_data = style_sheet.get("StyleSheetData")
        if has_get(style_data):
            return dict(style_data)

    default_run = style_run.get("DefaultRunData")
    if has_get(default_run):
        style_sheet = default_run.get("StyleSheet")
        if has_get(style_sheet):
            style_data = style_sheet.get("StyleSheetData")
            if has_get(style_data):
                return dict(style_data)

    return {}


def has_get(value: Any) -> bool:
    return value is not None and hasattr(value, "get")


def coerce_sequence(value: Any) -> list[Any]:
    if value is None:
        return []
    try:
        return list(value)
    except TypeError:
        return []


def to_color_channel(value: Any) -> int:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return 255
    numeric = max(0.0, min(1.0, numeric))
    return int(round(numeric * 255))


def to_float_or_none(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
