from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Color:
    a: int = 255
    r: int = 255
    g: int = 255
    b: int = 255

    def to_dict(self) -> dict[str, int]:
        return {
            "a": self.a,
            "r": self.r,
            "g": self.g,
            "b": self.b,
        }


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    def to_dict(self) -> dict[str, float]:
        return {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
        }


@dataclass
class SceneNode:
    node_type: str
    name: str
    frame: Rect
    anchor_x: float = 0.5
    anchor_y: float = 0.5
    visible: bool = True
    opacity: int = 255
    z_order: int = 0
    text: str | None = None
    font_size: float | None = None
    text_line_count: int | None = None
    text_color: Color | None = None
    asset_path: str | None = None
    source_name: str | None = None
    children: list["SceneNode"] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "type": self.node_type,
            "name": self.name,
            "frame": self.frame.to_dict(),
            "position": {
                "x": self.frame.x,
                "y": self.frame.y,
            },
            "size": {
                "width": self.frame.width,
                "height": self.frame.height,
            },
            "anchor": {
                "x": self.anchor_x,
                "y": self.anchor_y,
            },
            "visible": self.visible,
            "opacity": self.opacity,
            "zOrder": self.z_order,
            "text": self.text,
            "fontSize": self.font_size,
            "textLineCount": self.text_line_count,
            "textColor": self.text_color.to_dict() if self.text_color else None,
            "assetRef": self.asset_path,
            "sourceName": self.source_name,
            "children": [child.to_dict() for child in self.children],
        }


@dataclass(frozen=True)
class ExportRecord:
    node_name: str
    layer_name: str
    asset_path: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass
class ParseResult:
    root: SceneNode
    exports: list[ExportRecord]
    warnings: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root.to_dict(),
            "exports": [record.to_dict() for record in self.exports],
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True)
class OutputPaths:
    csd_path: Path
    debug_json_path: Path
    resource_dir: Path
    resource_prefix: str
