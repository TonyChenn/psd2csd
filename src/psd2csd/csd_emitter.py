from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import xml.etree.ElementTree as ET

from .csd_template import CsdTemplate
from .model import Color, Rect, SceneNode


DEFAULT_FONT_PATH = "ui/fonts/f0.ttf"


NODE_CTYPE = {
    "root": "GameLayerObjectData",
    "sprite": "SpriteObjectData",
    "image": "ImageViewObjectData",
    "button": "ButtonObjectData",
    "scrollview": "ScrollViewObjectData",
    "toggle": "CheckBoxObjectData",
    "text": "TextObjectData",
}


@dataclass
class EmitContext:
    next_tag: int = 1000
    next_action_tag: int = -1000

    def alloc_tag(self) -> int:
        value = self.next_tag
        self.next_tag += 1
        return value

    def alloc_action_tag(self) -> int:
        value = self.next_action_tag
        self.next_action_tag -= 1
        return value


def emit_csd(
    root_node: SceneNode,
    template: CsdTemplate,
    output_name: str,
    used_resources: Iterable[str],
) -> str:
    game_file = ET.Element("GameFile")

    property_group_attrs = dict(template.property_group)
    property_group_attrs["Name"] = output_name
    ET.SubElement(game_file, "PropertyGroup", property_group_attrs)

    content = ET.SubElement(game_file, "Content", {"ctype": "GameProjectContent"})
    inner_content = ET.SubElement(content, "Content")
    ET.SubElement(
        inner_content,
        "Animation",
        {
            "Duration": template.animation_duration,
            "Speed": format_number(template.animation_speed),
        },
    )

    context = EmitContext()
    root_element = build_node_element(
        node=root_node,
        parent_frame=None,
        context=context,
        tag_name=template.root_tag,
        override_ctype=template.root_ctype,
    )
    inner_content.append(root_element)

    used_resources_element = ET.SubElement(inner_content, "UsedResources")
    resource_paths = {path for path in used_resources if path}
    if tree_contains_text(root_node):
        resource_paths.add(DEFAULT_FONT_PATH)
    for resource in sorted(resource_paths):
        ET.SubElement(
            used_resources_element,
            "FileInfo",
            {
                "Type": "Normal",
                "Path": resource,
                "Plist": "",
            },
        )

    ET.indent(game_file, space="  ")
    xml_text = ET.tostring(
        game_file,
        encoding="utf-8",
        xml_declaration=False,
        short_empty_elements=True,
    ).decode("utf-8")
    return xml_text.replace("&#10;", "&#xA;")


def build_node_element(
    node: SceneNode,
    parent_frame: Rect | None,
    context: EmitContext,
    tag_name: str = "AbstractNodeData",
    override_ctype: str | None = None,
) -> ET.Element:
    ctype = override_ctype or NODE_CTYPE.get(node.node_type, "GameNodeObjectData")
    element = ET.Element(
        tag_name,
        build_node_attributes(node=node, parent_frame=parent_frame, context=context, ctype=ctype),
    )

    for child_builder in NODE_CHILD_RULES.get(node.node_type, default_children):
        child_builder(node, element, parent_frame)

    if node.children:
        children_element = ET.SubElement(element, "Children")
        for child in node.children:
            children_element.append(
                build_node_element(
                    node=child,
                    parent_frame=node.frame,
                    context=context,
                    tag_name="AbstractNodeData",
                )
            )

    return element


def build_node_attributes(
    node: SceneNode,
    parent_frame: Rect | None,
    context: EmitContext,
    ctype: str,
) -> dict[str, str]:
    attrs = {
        "Name": node.name,
        "ctype": ctype,
    }

    if node.node_type == "root":
        attrs["Name"] = root_object_name(ctype)
        attrs["Tag"] = str(context.alloc_tag())
        return attrs

    attrs["ActionTag"] = str(context.alloc_action_tag())
    attrs["Tag"] = str(context.alloc_tag())
    attrs["IconVisible"] = "False"

    if node.node_type in {"button", "scrollview", "toggle"}:
        attrs["TouchEnable"] = "True"

    margins = compute_margins(node.frame, parent_frame)
    if margins is not None:
        attrs.update(
            {
                "LeftMargin": format_number(margins["left"]),
                "RightMargin": format_number(margins["right"]),
                "TopMargin": format_number(margins["top"]),
                "BottomMargin": format_number(margins["bottom"]),
            }
        )

    if node.node_type == "text":
        if (node.text_line_count or 0) > 1:
            attrs["IsCustomSize"] = "True"
        attrs["LabelText"] = node.text or ""
        attrs["FontSize"] = format_int(node.font_size or 24)
        attrs["ShadowOffsetX"] = format_number(2)
        attrs["ShadowOffsetY"] = format_number(-2)
    if node.node_type == "button":
        attrs["FontSize"] = "14"
        attrs["ShadowOffsetX"] = format_number(2)
        attrs["ShadowOffsetY"] = format_number(-2)
        attrs["Scale9Width"] = format_int(node.frame.width)
        attrs["Scale9Height"] = format_int(node.frame.height)
    if node.node_type == "scrollview":
        attrs["BackColorAlpha"] = "102"
        attrs["ClipAble"] = "True"
        attrs["ColorAngle"] = format_number(90)
        attrs["Scale9Width"] = format_int(node.frame.width)
        attrs["Scale9Height"] = format_int(node.frame.height)
        attrs["ScrollDirectionType"] = "Vertical"
    if node.node_type == "image":
        attrs["Scale9Width"] = format_int(node.frame.width)
        attrs["Scale9Height"] = format_int(node.frame.height)
    if node.node_type == "toggle":
        attrs["CheckedState"] = "False"

    return attrs


def default_children(node: SceneNode, element: ET.Element, parent_frame: Rect | None) -> None:
    append_size(element, node.frame)
    if node.node_type != "root":
        append_anchor(element, node.anchor_x, node.anchor_y)
        append_position(element, node.frame, parent_frame, node.anchor_x, node.anchor_y)
        append_scale(element)
        append_color(element, resolve_node_color(node))
        append_pre_metrics(element, node.frame, parent_frame, node.anchor_x, node.anchor_y)


def sprite_children(node: SceneNode, element: ET.Element, parent_frame: Rect | None) -> None:
    default_children(node, element, parent_frame)
    if node.asset_path:
        ET.SubElement(element, "FileData", {"Type": "Normal", "Path": node.asset_path, "Plist": ""})
        ET.SubElement(element, "BlendFunc", {"Src": "770", "Dst": "771"})


def image_children(node: SceneNode, element: ET.Element, parent_frame: Rect | None) -> None:
    default_children(node, element, parent_frame)
    if node.asset_path:
        ET.SubElement(element, "FileData", {"Type": "Normal", "Path": node.asset_path, "Plist": ""})


def button_children(node: SceneNode, element: ET.Element, parent_frame: Rect | None) -> None:
    default_children(node, element, parent_frame)
    payload = {"Type": "Normal", "Path": node.asset_path or "", "Plist": ""}
    ET.SubElement(
        element,
        "TextColor",
        {"A": "255", "R": "65", "G": "65", "B": "70"},
    )
    ET.SubElement(
        element,
        "DisabledFileData",
        payload,
    )
    ET.SubElement(element, "PressedFileData", payload)
    ET.SubElement(element, "NormalFileData", payload)
    ET.SubElement(element, "OutlineColor", {"A": "255", "R": "255", "G": "0", "B": "0"})
    ET.SubElement(element, "ShadowColor", {"A": "255", "R": "110", "G": "110", "B": "110"})


def scrollview_children(node: SceneNode, element: ET.Element, parent_frame: Rect | None) -> None:
    default_children(node, element, parent_frame)
    ET.SubElement(element, "SingleColor", {"A": "255", "R": "255", "G": "150", "B": "100"})
    ET.SubElement(element, "FirstColor", {"A": "255", "R": "255", "G": "150", "B": "100"})
    ET.SubElement(element, "EndColor", {"A": "255", "R": "255", "G": "255", "B": "255"})
    ET.SubElement(
        element,
        "ColorVector",
        {"ScaleY": format_number(1)},
    )
    ET.SubElement(element, "InnerNodeSize", {"Width": format_number(node.frame.width), "Height": format_number(node.frame.height)})


def toggle_children(node: SceneNode, element: ET.Element, parent_frame: Rect | None) -> None:
    default_children(node, element, parent_frame)
    payload = {"Type": "Normal", "Path": node.asset_path or "", "Plist": ""}
    ET.SubElement(element, "NormalBackFileData", payload)
    ET.SubElement(element, "PressedBackFileData", payload)
    ET.SubElement(element, "DisableBackFileData", payload)
    ET.SubElement(element, "NodeNormalFileData", payload)
    ET.SubElement(element, "NodeDisableFileData", payload)


def text_children(node: SceneNode, element: ET.Element, parent_frame: Rect | None) -> None:
    default_children(node, element, parent_frame)
    ET.SubElement(
        element,
        "FontResource",
        {"Type": "Normal", "Path": DEFAULT_FONT_PATH, "Plist": ""},
    )
    ET.SubElement(element, "OutlineColor", {"A": "255", "R": "255", "G": "0", "B": "0"})
    ET.SubElement(element, "ShadowColor", {"A": "255", "R": "110", "G": "110", "B": "110"})


NODE_CHILD_RULES = {
    "root": (default_children,),
    "sprite": (sprite_children,),
    "image": (image_children,),
    "button": (button_children,),
    "scrollview": (scrollview_children,),
    "toggle": (toggle_children,),
    "text": (text_children,),
}


def compute_margins(frame: Rect, parent_frame: Rect | None) -> dict[str, float] | None:
    if parent_frame is None:
        return None

    left = frame.x - parent_frame.x
    top = frame.y - parent_frame.y
    right = parent_frame.width - left - frame.width
    bottom = parent_frame.height - top - frame.height
    return {
        "left": left,
        "right": right,
        "top": top,
        "bottom": bottom,
    }


def append_size(element: ET.Element, frame: Rect) -> None:
    ET.SubElement(
        element,
        "Size",
        {
            "X": format_number(frame.width),
            "Y": format_number(frame.height),
        },
    )


def append_anchor(element: ET.Element, anchor_x: float, anchor_y: float) -> None:
    attrs = sparse_xy_attrs("ScaleX", anchor_x, "ScaleY", anchor_y)
    ET.SubElement(element, "AnchorPoint", attrs)


def append_position(
    element: ET.Element,
    frame: Rect,
    parent_frame: Rect | None,
    anchor_x: float,
    anchor_y: float,
) -> None:
    if parent_frame is None:
        position_x = frame.width * anchor_x
        position_y = frame.height * anchor_y
    else:
        margins = compute_margins(frame, parent_frame)
        assert margins is not None
        position_x = margins["left"] + frame.width * anchor_x
        position_y = margins["bottom"] + frame.height * anchor_y

    ET.SubElement(
        element,
        "Position",
        sparse_xy_attrs("X", position_x, "Y", position_y),
    )


def append_scale(element: ET.Element) -> None:
    ET.SubElement(
        element,
        "Scale",
        {"ScaleX": format_number(1), "ScaleY": format_number(1)},
    )


def append_color(element: ET.Element, color: Color) -> None:
    ET.SubElement(
        element,
        "CColor",
        {"A": str(color.a), "R": str(color.r), "G": str(color.g), "B": str(color.b)},
    )


def format_number(value: float) -> str:
    rounded = round(float(value), 4)
    return f"{rounded:.4f}"


def format_int(value: float) -> str:
    return str(int(round(float(value))))


def tree_contains_text(node: SceneNode) -> bool:
    if node.node_type == "text":
        return True
    return any(tree_contains_text(child) for child in node.children)


def resolve_node_color(node: SceneNode) -> Color:
    if node.node_type == "text" and node.text_color is not None:
        return node.text_color
    return Color(a=node.opacity, r=255, g=255, b=255)


def append_pre_metrics(
    element: ET.Element,
    frame: Rect,
    parent_frame: Rect | None,
    anchor_x: float,
    anchor_y: float,
) -> None:
    if parent_frame is None or parent_frame.width == 0 or parent_frame.height == 0:
        ET.SubElement(element, "PrePosition", {})
        ET.SubElement(element, "PreSize", {"X": format_number(0), "Y": format_number(0)})
        return

    margins = compute_margins(frame, parent_frame)
    assert margins is not None
    position_x = margins["left"] + frame.width * anchor_x
    position_y = margins["bottom"] + frame.height * anchor_y
    pre_position = sparse_xy_attrs("X", position_x / parent_frame.width, "Y", position_y / parent_frame.height)
    pre_size = sparse_xy_attrs("X", frame.width / parent_frame.width, "Y", frame.height / parent_frame.height)
    ET.SubElement(element, "PrePosition", pre_position)
    ET.SubElement(element, "PreSize", pre_size)


def sparse_xy_attrs(x_name: str, x_value: float, y_name: str, y_value: float) -> dict[str, str]:
    attrs: dict[str, str] = {}
    if abs(float(x_value)) > 1e-9:
        attrs[x_name] = format_number(x_value)
    if abs(float(y_value)) > 1e-9:
        attrs[y_name] = format_number(y_value)
    return attrs


def root_object_name(ctype: str) -> str:
    if ctype == "GameLayerObjectData":
        return "Layer"
    if ctype == "GameNodeObjectData":
        return "Node"
    return "Object"
