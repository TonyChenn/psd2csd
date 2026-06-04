from __future__ import annotations

from dataclasses import dataclass
import re


SUPPORTED_NODE_TYPES = {
    "sprite",
    "button",
    "image",
    "scrollview",
    "toggle",
    "text",
}

NODE_TYPE_ALIASES = {
    "iamge": "image",
}

_INVALID_FILENAME_CHARS = re.compile(r"[^A-Za-z0-9_.-]+")


class NamingError(ValueError):
    """Raised when a PSD layer name does not match the export convention."""


@dataclass(frozen=True)
class ParsedLayerName:
    node_type: str
    node_name: str


def parse_layer_name(name: str | None) -> ParsedLayerName | None:
    if not name or not name.startswith("_@"):
        return None

    body = name[2:]
    if "_" not in body:
        raise NamingError(f"Layer '{name}' must match '_@type_name'.")

    node_type, node_name = body.split("_", 1)
    node_type = NODE_TYPE_ALIASES.get(node_type, node_type)

    if node_type not in SUPPORTED_NODE_TYPES:
        raise NamingError(
            f"Layer '{name}' uses unsupported node type '{node_type}'."
        )
    if not node_name:
        raise NamingError(f"Layer '{name}' is missing a node name.")

    return ParsedLayerName(node_type=node_type, node_name=node_name)


def sanitize_filename(name: str) -> str:
    sanitized = _INVALID_FILENAME_CHARS.sub("_", name).strip("._")
    return sanitized or "node"
