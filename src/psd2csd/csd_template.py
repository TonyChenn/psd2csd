from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import xml.etree.ElementTree as ET


@dataclass
class CsdTemplate:
    property_group: dict[str, str] = field(
        default_factory=lambda: {
            "Type": "Layer",
            "Name": "Scene",
            "ID": "00000000-0000-0000-0000-000000000000",
            "Version": "2.3.3.0",
        }
    )
    root_tag: str = "ObjectData"
    root_ctype: str = "GameLayerObjectData"
    animation_duration: str = "0"
    animation_speed: str = "1.0000"


def load_template(sample_path: Path | None) -> CsdTemplate:
    if sample_path is None:
        return CsdTemplate()

    tree = ET.parse(sample_path)
    root = tree.getroot()
    template = CsdTemplate()

    property_group = root.find("PropertyGroup")
    if property_group is not None:
        template.property_group = dict(property_group.attrib)

    object_node = root.find(".//ObjectData")
    if object_node is None:
        object_node = root.find(".//AbstractNodeData")
    if object_node is not None:
        template.root_tag = object_node.tag
        template.root_ctype = object_node.attrib.get("ctype", template.root_ctype)

    animation_node = root.find(".//Animation")
    if animation_node is not None:
        template.animation_duration = animation_node.attrib.get(
            "Duration", template.animation_duration
        )
        template.animation_speed = animation_node.attrib.get(
            "Speed", template.animation_speed
        )

    return template
