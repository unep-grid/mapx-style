"""SVG compatibility normalization for Geoserver/Batik uploads."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

SVG_NS = "http://www.w3.org/2000/svg"
XML_DECL_RE = re.compile(r"^\s*<\?xml[^?]*\?>\s*", re.IGNORECASE)
NUMERIC_PX_RE = re.compile(r"^([+-]?(?:\d+(?:\.\d*)?|\.\d+))px$")
WHITESPACE_RE = re.compile(r"\s+")
PARAM_VALUE_RE = re.compile(r"^param\([^)]*\)$")

ET.register_namespace("", SVG_NS)


class SvgCompatibilityError(ValueError):
    """Raised when an SVG cannot be parsed or normalized safely."""


def normalize_svg_text(svg_text: str, source: str | Path = "<svg>") -> str:
    """Return an SVG string normalized for Geoserver/Batik compatibility."""
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as exc:
        raise SvgCompatibilityError(f"{source}: invalid SVG XML: {exc}") from exc

    if _local_name(root.tag) != "svg":
        raise SvgCompatibilityError(f"{source}: root element is not <svg>")

    _normalize_root_size(root)

    for elem in root.iter():
        _normalize_path_data(elem)
        _normalize_param_style(elem)

    out = ET.tostring(root, encoding="unicode", short_empty_elements=True)
    out = XML_DECL_RE.sub("", out).strip()
    try:
        ET.fromstring(out)
    except ET.ParseError as exc:
        raise SvgCompatibilityError(f"{source}: normalized SVG is invalid XML: {exc}") from exc
    return out + "\n"


def normalize_svg_file(path: Path) -> str:
    """Read and normalize an SVG file."""
    return normalize_svg_text(path.read_text(encoding="utf-8"), path)


def write_normalized_svg(source: Path, dest: Path) -> None:
    """Write a normalized copy of source to dest."""
    dest.write_text(normalize_svg_file(source), encoding="utf-8")


def _normalize_root_size(root: ET.Element) -> None:
    for attr in ("width", "height"):
        value = root.get(attr)
        if value:
            match = NUMERIC_PX_RE.match(value.strip())
            if match:
                root.set(attr, match.group(1))


def _normalize_path_data(elem: ET.Element) -> None:
    d = elem.get("d")
    if d:
        elem.set("d", WHITESPACE_RE.sub(" ", d).strip())


def _normalize_param_style(elem: ET.Element) -> None:
    style = elem.get("style")
    if not style:
        return

    keep: list[str] = []
    for declaration in style.split(";"):
        declaration = declaration.strip()
        if not declaration:
            continue
        if ":" not in declaration:
            keep.append(declaration)
            continue
        prop, value = declaration.split(":", 1)
        prop = prop.strip()
        value = value.strip()
        if prop and PARAM_VALUE_RE.match(value):
            elem.set(prop, value)
        else:
            keep.append(f"{prop}:{value}" if prop else declaration)

    if keep:
        elem.set("style", ";".join(keep))
    else:
        elem.attrib.pop("style", None)


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]
